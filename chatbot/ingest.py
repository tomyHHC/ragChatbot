"""
文件匯入腳本

用法：
    python ingest.py                    # 處理 upload_doc/ 所有文件
    python ingest.py path/to/file.txt   # 處理單一文件

流程：upload_doc/ → 切塊 → embedding → Supabase → trained_doc/
支援格式（模組 2）：.txt、.md
"""
import os
import sys
import shutil
from pathlib import Path
from dotenv import load_dotenv
from supabase import create_client
import embeddings

load_dotenv()

UPLOAD_DIR = Path(__file__).parent.parent / "upload_doc"
TRAINED_DIR = Path(__file__).parent.parent / "trained_doc"

CHUNK_SIZE = 800    # 字元數
CHUNK_OVERLAP = 150

supabase = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_KEY"),
)


# ── 文字切塊 ────────────────────────────────────────────────────

def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """將長文本切成有 overlap 的 chunks。優先在段落邊界切割。"""
    # 先按段落分割，再合併到 chunk_size
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""

    for para in paragraphs:
        if len(current) + len(para) + 2 <= chunk_size:
            current = (current + "\n\n" + para).strip()
        else:
            if current:
                chunks.append(current)
            # 段落本身超過 chunk_size 時，強制切割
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

    return chunks


# ── 讀取文件 ────────────────────────────────────────────────────

def read_file(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix in (".txt", ".md"):
        return path.read_text(encoding="utf-8")
    raise ValueError(f"Unsupported file type: {suffix}（模組 7 將加入 PDF/DOCX 支援）")


# ── 存入 Supabase ────────────────────────────────────────────────

def store_chunks(chunks: list[str], source_file: str):
    print(f"  Embedding {len(chunks)} chunks...")
    vectors = embeddings.embed_batch(chunks)

    rows = [
        {
            "content": chunk,
            "embedding": vector,
            "source_file": source_file,
            "chunk_index": i,
        }
        for i, (chunk, vector) in enumerate(zip(chunks, vectors))
    ]

    supabase.table("documents").insert(rows).execute()
    print(f"  ✅ Stored {len(rows)} chunks from '{source_file}'")


# ── 主流程 ──────────────────────────────────────────────────────

def process_file(path: Path):
    print(f"\n📄 Processing: {path.name}")
    try:
        text = read_file(path)
        if not text.strip():
            print(f"  ⚠️  Empty file, skipping.")
            return

        chunks = split_text(text)
        print(f"  Split into {len(chunks)} chunks")

        store_chunks(chunks, source_file=path.name)

        dest = TRAINED_DIR / path.name
        shutil.move(str(path), str(dest))
        print(f"  📦 Moved to trained_doc/{path.name}")

    except Exception as e:
        print(f"  ❌ Error: {e}")
        raise


def main():
    TRAINED_DIR.mkdir(exist_ok=True)

    # 單一文件模式
    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if not target.exists():
            print(f"File not found: {target}")
            sys.exit(1)
        process_file(target)
        return

    # 批次模式：掃描 upload_doc/
    files = [f for f in UPLOAD_DIR.iterdir() if f.is_file() and f.suffix.lower() in (".txt", ".md")]
    if not files:
        print(f"No .txt or .md files found in {UPLOAD_DIR}")
        return

    print(f"Found {len(files)} file(s) to process")
    for f in sorted(files):
        process_file(f)

    print("\n✅ Ingestion complete.")


if __name__ == "__main__":
    main()
