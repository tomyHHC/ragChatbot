# 進度

追蹤 LINE RAG 系統各模組的建構狀態。完成模組後更新此文件。

## 慣例
- `[ ]` = 未開始
- `[-]` = 進行中
- `[x]` = 已完成

## 模組

### 模組 1：Claude 替換 Chatbase
**目標：** LINE bot 改接 Claude API，保留基本對話功能
- [x] 移除 Chatbase 相關程式碼
- [x] 整合 Anthropic SDK
- [x] lineapi.py 呼叫 Claude 生成回應
- [x] .env 配置 ANTHROPIC_API_KEY

**驗證：** 在 LINE 傳訊息，收到 Claude 生成的回覆（非 Chatbase）✅

---

### 模組 2：文件處理 Pipeline
**目標：** ingest.py 讀取 upload_doc/，切塊、embedding、存入 Supabase pgvector，完成後移至 trained_doc/
- [ ] 建立 Supabase documents 資料表（含 pgvector）
- [ ] ingest.py：讀取文件 → 切塊 → embedding → 存 DB
- [ ] 處理完成後將文件移至 trained_doc/
- [ ] embeddings.py：封裝 OpenAI text-embedding-3-small

**驗證：** 執行 `python ingest.py`，upload_doc/ 文件消失，trained_doc/ 出現，Supabase 有向量資料

---

### 模組 3：RAG 檢索整合
**目標：** lineapi.py 串接 rag_engine.py，依用戶問題從向量 DB 檢索相關段落再交給 Claude
- [ ] rag_engine.py：向量相似度搜索
- [ ] rag_engine.py：組合 context + 問題 → prompt → Claude
- [ ] lineapi.py 改呼叫 rag_engine 而非直接呼叫 Claude

**驗證：** 問知識庫中存在的問題，回答引用文件內容

---

### 模組 4：對話記憶
**目標：** 以 LINE user_id 為 key，在 Supabase 存儲對話歷史，讓 Claude 有上下文
- [ ] 建立 Supabase conversations 資料表
- [ ] memory.py：讀取 / 寫入對話歷史
- [ ] rag_engine.py 整合對話歷史到 prompt

**驗證：** 連續問「我叫什麼名字？」→「你記得我的名字嗎？」，Claude 能正確回憶

---

### 模組 5：紀錄管理（去重）
**目標：** 用內容 hash 避免重複匯入同一文件
- [ ] ingest.py 計算文件 hash
- [ ] Supabase 儲存已匯入文件的 hash
- [ ] 重複文件跳過並記錄 log

**驗證：** 同一文件匯入兩次，第二次顯示「已存在，跳過」，DB 無重複資料

---

### 模組 6：元數據提取
**目標：** 用 Claude 結構化提取文件標題、日期、摘要等元數據，存入 DB
- [ ] 定義 Pydantic 元數據 schema
- [ ] ingest.py 呼叫 Claude 提取元數據
- [ ] 元數據存入 Supabase documents 資料表

**驗證：** 匯入文件後，Supabase 顯示正確的標題 / 日期 / 摘要欄位

---

### 模組 7：多格式支援
**目標：** 用 docling 支援 PDF、DOCX、HTML、Markdown 等格式
- [ ] 安裝並整合 docling
- [ ] ingest.py 依副檔名選擇解析器
- [ ] 測試各格式文件

**驗證：** 分別匯入 .pdf、.docx、.md 文件，全部成功處理並能被檢索

---

### 模組 8：混合搜索 + 重排序
**目標：** 結合向量搜索 + 關鍵字搜索（BM25），用 LLM 重排序提升檢索品質
- [ ] Supabase 啟用全文搜索
- [ ] rag_engine.py 實作混合搜索（RRF 融合）
- [ ] LLM 重排序相關段落

**驗證：** 搜索結果比純向量搜索更精準，能找到關鍵字完全匹配的段落
