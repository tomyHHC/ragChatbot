# CLAUDE.md

LINE 官方帳號 RAG 系統。用戶在 LINE 聊天，AI 從已訓練的文件知識庫中檢索並回答。

## 技術棧
- 後端：Python + Flask（現有）
- 向量 DB：Supabase（Postgres + pgvector）
- LLM：Claude（Anthropic SDK）
- Embedding：OpenAI text-embedding-3-small
- 文件解析：docling（PDF/DOCX/HTML/Markdown）
- 可觀測性：LangSmith

## 架構

```
upload_doc/          ← 放待訓練文件
trained_doc/         ← 訓練完成後自動移入

LINE User
   ↓ (webhook)
Flask app.py
   ↓
lineapi.py  →  rag_engine.py  →  Supabase pgvector
                    ↓
              Claude API (Anthropic)
                    ↓
              回應 LINE 用戶
```

## 資料夾結構
```
chatbot/
  app.py            # Flask 入口
  lineapi.py        # LINE webhook 處理
  rag_engine.py     # RAG 核心（檢索 + 生成）
  ingest.py         # 文件處理腳本
  embeddings.py     # embedding 工具
  memory.py         # 對話記憶管理
upload_doc/         # 待訓練文件放這裡
trained_doc/        # 訓練完成文件移到這裡
.env                # 環境變數
```

## 規則
- Python 後端必須使用 `venv` 虛擬環境
- 不使用 LangChain / LangGraph — 僅使用原始 SDK 調用
- 使用 Pydantic 做結構化 LLM 輸出
- 不建 React 前端，LINE 是唯一聊天介面
- 無 Supabase Auth（LINE 本身提供身份，以 user_id 為 key）
- 無 SSE / Realtime（LINE webhook 是同步回應）
- 憑證全部放 .env，不寫死在程式碼裡
- 知識庫共用（所有 LINE 用戶查同一知識庫）
- 文件匯入流程：upload_doc/ → 處理 → trained_doc/

## 規劃
- 將所有計劃保存到 `.agent/plans/` 文件夾
- 命名慣例：`{序號}.{計劃名稱}.md`（例如 `1.Claude替換.md`、`2.文件處理.md`）
- 計劃應足夠詳細，可以無歧義地執行
- 計劃中的每個任務必須包含至少一個驗證測試來確認其正常工作
- 評估複雜度和一次性可行性：
  - ✅ **簡單** - 可一次執行，低風險
  - ⚠️ **中等** - 可能需要迭代，有一定複雜性
  - 🔴 **複雜** - 執行前拆分為子計劃

## 開發流程
1. **規劃** - 創建詳細計劃並保存到 `.agent/plans/`
2. **構建** - 執行計劃來實現功能
3. **驗證** - 測試並驗證實現是否正確工作
4. **迭代** - 修復驗證中發現的任何問題

## 進度
查看 PROGRESS.md 了解當前模組狀態。完成任務後更新它。
