# 丹丹漢堡 AI 智慧客服（練習版）

用客服資料 Excel 建立知識庫，並提供一個會查知識庫回答問題的聊天網頁。全部在自己的電腦上執行。

> 所有資料都是虛構的練習內容，不代表丹丹漢堡的實際資訊或政策，請勿對外使用。

## 執行結果

![聊天前台畫面：顧客詢問雞腿堡價格和分店，客服依知識庫回答，並附上參考資料](docs/demo.jpg)

顧客輸入問題後，客服會依知識庫回答。點開「查到的參考資料」可以看到回答的依據。

## 目前進度

已完成：

- 整理客服資料 Excel，共 13 張工作表（門市、菜單、套餐、訂餐、外送、客訴、過敏原、FAQ 等）
- 用 Ollama 的 `bge-m3` 模型，在本機把資料轉成向量
- 將 90 筆資料存進 ChromaDB，並可用問句搜尋
- 聊天前台：搜尋相關資料後，由本機的 `gemma3:4b` 模型組成回答，並附上參考資料

尚未完成：

- 沒有連接真實的訂單系統，也沒有真正的真人客服轉接，只會顯示提示。

## 運作方式

```text
Excel ──> ingest.py ──> Ollama（bge-m3）產生向量 ──> ChromaDB
問句 ───> 聊天前台 ──> 從 ChromaDB 找出相關資料 ──> Ollama（gemma3:4b）組成回答
```

## 安裝

需要先安裝 [Python 3.10+](https://www.python.org/)、[Git](https://git-scm.com/) 和 [Ollama](https://ollama.com/)。以下指令以 Windows PowerShell 為例。

```powershell
git clone https://github.com/Yunxiang777/DanDan_AI_Customer_Service.git
cd DanDan_AI_Customer_Service
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull bge-m3
ollama pull gemma3:4b
```

`bge-m3`（約 1.2 GB）負責搜尋，`gemma3:4b`（約 3.3 GB）負責回答。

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

### 3. 開啟聊天前台

ChromaDB 和 Ollama 都要開著，再於專案資料夾執行：

```powershell
.\.venv\Scripts\python.exe chat\server.py
```

打開 <http://localhost:8100> 就能提問。這個網頁只有自己的電腦連得到。

沒有獨立顯示卡時，回答會比較慢。想換成其他 Ollama 模型，先 `ollama pull`，再於啟動前設定：

```powershell
$env:CHAT_MODEL = "模型名稱"
```

小模型可能答錯，正式使用前必須人工審核。食安、過敏反應、退款，以及查詢訂單，會依關鍵字直接顯示固定回覆，不經過模型。關鍵字和回覆寫在 `chat/server.py` 的 `FIXED_REPLIES`，Excel 的客訴規則有變時要一起改。

### 4. 只測試搜尋（選用）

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
- `00_專案說明` 和 `10_客服人設與回答規範` 標記為 `guideline`，其他標記為 `knowledge`。搜尋只會找 `knowledge`；客服人設則放進對話模型的指示。
- `12_測試問題集` 不會匯入，因為裡面有預期答案，會干擾搜尋結果。它適合用來測試搜尋效果。

## 檔案

| 檔案 | 用途 |
|---|---|
| `Dandan_AI_Customer_Service_Practice_Data.xlsx` | 客服資料來源 |
| `ingest.py` | 匯入與搜尋 |
| `chat/server.py` | 聊天前台的伺服器：搜尋資料、呼叫模型 |
| `chat/static/index.html` | 聊天網頁 |
| `chroma-config.yaml` | ChromaDB 設定 |
| `requirements.txt` | Python 套件 |

## 常見問題

- **網頁顯示 Network Error：** 確認 ChromaDB 是用 `chroma-config.yaml` 啟動的，而且 Server URL 是 `http://localhost:8000`。網頁必須從 `http://localhost:8090` 開啟。
- **連不到 `localhost:11434`：** Ollama 沒有開啟。
- **找不到模型 `bge-m3`：** 執行 `ollama pull bge-m3`。
