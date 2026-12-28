# 丹丹漢堡 AI 智慧客服（練習版）

把客服資料 Excel 轉成向量，存進 ChromaDB，讓程式可以用一般問句找到相關的客服資料。

> 所有資料都是虛構的練習內容，不代表丹丹漢堡的實際資訊或政策，請勿對外使用。

## 目前進度

已完成：

- 整理客服資料 Excel，共 13 張工作表（門市、菜單、套餐、訂餐、外送、客訴、過敏原、FAQ 等）
- 用 Ollama 的 `bge-m3` 模型，在本機把資料轉成向量
- 將 90 筆資料存進 ChromaDB，並可用問句搜尋

尚未完成：

- 還沒有接上會回答問題的 AI。目前只會列出相關資料，不會產生客服回覆。

## 運作方式

```text
Excel ──> ingest.py ──> Ollama（bge-m3）產生向量 ──> ChromaDB
問句 ───> ingest.py --query ──> 轉成向量 ──> 從 ChromaDB 找出最相關的 3 筆
```

## 安裝

需要先安裝 [Python 3.10+](https://www.python.org/)、[Git](https://git-scm.com/) 和 [Ollama](https://ollama.com/)。以下指令以 Windows PowerShell 為例。

```powershell
git clone https://github.com/Yunxiang777/DanDan_AI_Customer_Service.git
cd DanDan_AI_Customer_Service
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull bge-m3
```

`bge-m3` 約 1.2 GB。

## 使用

### 1. 啟動 ChromaDB

在專案資料夾執行，並讓這個視窗保持開啟：

```powershell
.\.venv\Scripts\chroma.exe run chroma-config.yaml
```

資料會存在專案裡的 `chroma-data` 資料夾。

### 2. 匯入資料

確認 Ollama 已開啟，再開另一個視窗，在專案資料夾執行：

```powershell
.\.venv\Scripts\python.exe ingest.py
```

看到「共 90 筆，向量維度 1024」就是成功。改完 Excel 後重跑同一行即可：既有資料會更新、不會重複，Excel 裡刪掉的列也會一併移除。

### 3. 搜尋

```powershell
.\.venv\Scripts\python.exe ingest.py --query "奶茶可以喝嗎"
```

會列出最相關的 3 筆，距離越小越相關。即使知識庫沒有答案，也一樣會列出最接近的 3 筆。

### 用網頁查看資料（選用）

可搭配 [chromadb-ui](https://github.com/BlackyDrum/chromadb-ui)，需要另外安裝 [Node.js](https://nodejs.org/)。請在專案資料夾以外的地方執行：

```powershell
git clone https://github.com/BlackyDrum/chromadb-ui.git
cd chromadb-ui
npm install
npm run dev
```

打開 <http://localhost:8090>，把 Server URL 改成 `http://localhost:8000` 後連線，選擇 `dandan_customer_service`。

## 資料怎麼存

- Excel 每一列是一筆資料，ID 是「工作表編號:第一欄內容」，例如 `02:D001`。
- `00_專案說明` 和 `10_客服人設與回答規範` 標記為 `guideline`，其他標記為 `knowledge`。`--query` 只搜尋 `knowledge`。
- `12_測試問題集` 不會匯入，因為裡面有預期答案，會干擾搜尋結果。它適合用來測試搜尋效果。

## 檔案

| 檔案 | 用途 |
|---|---|
| `Dandan_AI_Customer_Service_Practice_Data.xlsx` | 客服資料來源 |
| `ingest.py` | 匯入與搜尋 |
| `chroma-config.yaml` | ChromaDB 設定 |
| `requirements.txt` | Python 套件 |

## 常見問題

- **網頁顯示 Network Error：** 確認 ChromaDB 是用 `chroma-config.yaml` 啟動的，而且 Server URL 是 `http://localhost:8000`。網頁必須從 `http://localhost:8090` 開啟。
- **連不到 `localhost:11434`：** Ollama 沒有開啟。
- **找不到模型 `bge-m3`：** 執行 `ollama pull bge-m3`。
