"""
文件匯入腳本

用法：
  # 在 ragChatbot/ 根目錄
  ./ingest.sh                        # 批次處理 upload_doc/ 所有文件
  ./ingest.sh upload_doc/test.pdf    # 單一文件

流程：upload_doc/ → 切塊 → embedding → Supabase → trained_doc/
支援格式：.txt, .md, .pdf, .docx, .xlsx, .jpg, .jpeg, .png

優化：
- Contextual Chunking：每個 chunk 前附加 Claude 生成的文件背景
- Excel → pandas Markdown Table 格式
- 元數據：file_type、document_summaries 表
- 並發處理：ThreadPoolExecutor 加速多文件批次處理
"""
import os
import sys
import base64
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client
import anthropic
import pandas as pd
import embeddings

load_dotenv(Path(__file__).parent.parent / ".env")

UPLOAD_DIR = Path(__file__).parent.parent / "upload_doc"
TRAINED_DIR = Path(__file__).parent.parent / "trained_doc"

CHUNK_SIZE = 800
CHUNK_OVERLAP = 150
CONTEXT_DOC_LIMIT = 8000   # 傳給 Claude 生成背景的最大字元數

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".xlsx", ".jpg", ".jpeg", ".png"}

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY"),
)

_anthropic = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))


# ── 文字切塊 ────────────────────────────────────────────────────

def split_text(text: str, source_name: str = "", chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """將長文本切成有 overlap 的 chunks。優先在段落邊界切割，並附加來源標記。"""
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            if len(para) > chunk_size:
                for i in range(0, len(para), chunk_size - overlap):
                    chunk = para[i:i + chunk_size]
                    if chunk:
                        chunks.append(chunk)
                current = ""
            else:
                current = para

    if current:
        chunks.append(current)

    if source_name:
        chunks = [f"Source: {source_name}\nContent: {c}" for c in chunks]

    return chunks


# ── Contextual Retrieval ─────────────────────────────────────────

def generate_doc_context(full_text: str, source_file: str) -> str:
    """
    使用 Claude 為整份文件生成簡短背景說明。
    基於 Anthropic Contextual Retrieval 最佳實踐。
    """
    truncated = full_text[:CONTEXT_DOC_LIMIT]
    prompt = (
        f"以下是一份文件的內容（檔名：{source_file}）：\n\n"
        f"<document>\n{truncated}\n</document>\n\n"
        "請用 2-3 句話描述這份文件的主題與核心內容，作為每個段落的背景說明。"
        "只輸出描述本身，不要加任何前綴或解釋。"
    )
    response = _anthropic.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=256,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text.strip()


def apply_context_to_chunks(chunks: list[str], doc_context: str) -> list[str]:
    """在每個 chunk 前加入文件背景，提升檢索準確性。"""
    prefix = f"[文件背景：{doc_context}]\n\n"
    return [prefix + chunk for chunk in chunks]


# ── 各格式讀取 ────────────────────────────────────────────────────

def read_txt(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def read_pdf_docx(path: Path) -> str:
    from docling.document_converter import DocumentConverter
    converter = DocumentConverter()
    result = converter.convert(str(path))
    return result.document.export_to_markdown()


def read_xlsx(path: Path) -> str:
    """使用 pandas 將 Excel 轉為 Markdown 表格，LLM 對此結構有更強的空間推理能力。"""
    sheets: dict = pd.read_excel(path, sheet_name=None)
    parts = []
    for sheet_name, df in sheets.items():
        parts.append(f"### Sheet: {sheet_name}")
        df = df.fillna("")
        parts.append(df.to_markdown(index=False))
    return "\n\n".join(parts)


def read_image(path: Path) -> str:
    """使用 Claude vision 從圖片提取文字內容。"""
    suffix = path.suffix.lower()
    media_type_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
    media_type = media_type_map[suffix]
    image_data = base64.standard_b64encode(path.read_bytes()).decode("utf-8")

    message = _anthropic.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {"type": "base64", "media_type": media_type, "data": image_data},
                },
                {
                    "type": "text",
                    "text": "請擷取並輸出這張圖片中所有的文字內容，保持原始排版結構。若圖片無文字，請描述圖片內容。",
                },
            ],
        }],
    )
    return message.content[0].text


def read_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):
        return read_txt(path)
    elif suffix in (".pdf", ".docx"):
        return read_pdf_docx(path)
    elif suffix == ".xlsx":
        return read_xlsx(path)
    elif suffix in (".jpg", ".jpeg", ".png"):
        return read_image(path)
    else:
        raise ValueError(f"不支援的格式: {suffix}")


# ── 存入 Supabase ────────────────────────────────────────────────

def save_summary(source_file: str, summary: str, file_type: str):
    """將文件摘要存入 document_summaries 表（upsert 避免重複）。"""
    supabase.table("document_summaries").upsert({
        "source_file": source_file,
        "summary": summary,
        "file_type": file_type,
    }, on_conflict="source_file").execute()


def store_chunks(chunks: list[str], source_file: str, file_type: str):
    print(f"  Embedding {len(chunks)} chunks...")
    vectors = embeddings.embed_batch(chunks)

    rows = [
        {
            "content": chunk,
            "embedding": vector,
            "source_file": source_file,
            "chunk_index": i,
            "file_type": file_type,
        }
        for i, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]

    supabase.table("documents").insert(rows).execute()
    print(f"  ✅ Stored {len(rows)} chunks from '{source_file}'")


def sync_deleted_files():
    """比對 trained_doc/ 與 Supabase，刪除已移除文件的記錄。"""
    print("\n🔄 Syncing deleted files...")

    trained_files = {
        f.name
        for f in TRAINED_DIR.iterdir()
        if f.is_file() and not f.name.startswith(".")
    }

    response = supabase.table("documents").select("source_file").execute()
    db_files = {row["source_file"] for row in response.data}

    orphaned = db_files - trained_files
    if not orphaned:
        print("  No orphaned records found.")
        return

    for filename in sorted(orphaned):
        supabase.table("documents").delete().eq("source_file", filename).execute()
        supabase.table("document_summaries").delete().eq("source_file", filename).execute()
        print(f"  Deleted records for: {filename}")

    print(f"  Sync complete. Removed {len(orphaned)} orphaned file(s).")


# ── 主流程 ──────────────────────────────────────────────────────

def process_file(path: Path):
    print(f"\n📄 Processing: {path.name}")
    file_type = path.suffix.lower().lstrip(".")

    try:
        text = read_file(path)
        if not text.strip():
            print(f"  ⚠️  Empty file, skipping.")
            return

        # 1. 生成文件背景（Contextual Retrieval）
        print(f"  Generating document context...")
        doc_context = generate_doc_context(text, path.name)
        print(f"  Context: {doc_context[:80]}...")

        # 2. 切塊（含來源標記）+ 附加背景
        chunks = split_text(text, source_name=path.name)
        contextual_chunks = apply_context_to_chunks(chunks, doc_context)
        print(f"  Split into {len(contextual_chunks)} contextual chunks")

        # 3. 存摘要
        save_summary(path.name, doc_context, file_type)

        # 4. embedding + 存入 Supabase
        store_chunks(contextual_chunks, source_file=path.name, file_type=file_type)

        # 5. 移至 trained_doc
        dest = TRAINED_DIR / path.name
        shutil.move(str(path), str(dest))
        print(f"  📦 Moved to trained_doc/{path.name}")

    except Exception as e:
        print(f"  ❌ Error: {e}")
        raise


def main():
    TRAINED_DIR.mkdir(exist_ok=True)
    sync_deleted_files()  # always sync before processing

    if len(sys.argv) > 1:
        arg = sys.argv[1]

        if arg in ("--sync", "sync"):
            return  # sync already ran above

        target = Path(arg)
        if not target.exists():
            print(f"File not found: {target}")
            sys.exit(1)
        process_file(target)
        return

    files = [f for f in UPLOAD_DIR.iterdir() if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS]
    if not files:
        print(f"No supported files found in {UPLOAD_DIR}")
        print(f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        return

    print(f"Found {len(files)} file(s) to process")
    max_workers = min(4, len(files))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_file, f): f for f in sorted(files)}
        for future in as_completed(futures):
            f = futures[future]
            try:
                future.result()
            except Exception as e:
                print(f"\n❌ Failed: {f.name} — {e}")

    print("\n✅ Ingestion complete.")


if __name__ == "__main__":
    main()
