# 03 API 與資料庫

## 聊天 API

### `GET /`

傳回聊天網頁。其他 GET 路徑一律回 404。

### `POST /api/chat`

必須帶 `Content-Type: application/json`。

```json
{
  "question": "那套餐呢？",
  "history": [
    {"role": "user", "content": "雞腿堡多少錢？"},
    {"role": "assistant", "content": "雞腿堡的練習價格是 75 元。"}
  ]
}
```

| 欄位 | 必填 | 規則 |
|---|---|---|
| `question` | 是 | 去除頭尾空白後 1～300 字 |
| `history` | 否 | 只使用最後 6 則；`role` 只能是 `user` 或 `assistant`；每則只取前 1000 字 |

整個請求最大 64 KB。

### 成功回應

HTTP 200，格式為 `application/x-ndjson`：**每一行是一個 JSON 事件**，依序傳回。

```json
{"type": "sources", "sources": [{"id": "04:C001", "text": "【套餐與加購】\n方案代碼：C001\n…"}], "handoff": null}
{"type": "token", "text": "雞腿堡"}
{"type": "token", "text": "套餐"}
{"type": "done"}
```

| 事件 | 說明 |
|---|---|
| `sources` | 第一個事件。`sources` 是參考資料；`handoff` 是 `null`、`normal`（需要真人處理）或 `urgent`（優先處理） |
| `token` | 回答的一小段文字，依序接起來就是完整回答 |
| `done` | 回答完成 |
| `error` | 處理失敗，`message` 是可以直接顯示的說明 |

固定回覆也使用相同格式：`sources` 是空陣列，`handoff` 不是 `null`，全部文字放在一個 `token`。

> 開始傳送後才發生的錯誤（例如 Ollama 沒開），HTTP 狀態仍是 200，要看 `error` 事件。沒收到 `done` 就代表回答不完整。

### 請求錯誤

格式為 `{"message": "說明"}`。

| 狀態碼 | 原因 |
|---|---|
| 400 | JSON 格式錯誤、問題空白或過長、對話紀錄格式錯誤、請求過大 |
| 404 | 路徑不存在（傳回的是 HTML，不是 JSON） |
| 415 | `Content-Type` 不是 `application/json` |

## 資料庫

使用 ChromaDB 預設的 `default_tenant` 和 `default_database`。

| 項目 | 值 |
|---|---|
| Collection | `dandan_customer_service` |
| 筆數 | 90（V1.0 資料） |
| 向量維度 | 1024（`bge-m3`） |
| 距離計算 | cosine，越小越相關；由 `ingest.search()` 直接比對全部資料 |

### 一筆資料的內容

| 部分 | 範例 |
|---|---|
| `id` | `08:奶茶`（工作表編號:第一欄內容） |
| `document` | `【過敏原與飲食提醒】`，換行後接每個欄位的 `欄位：內容` |
| `embedding` | 1024 個數字 |
| `metadata` | 見下表 |

| metadata 欄位 | 範例 | 用途 |
|---|---|---|
| `category` | `過敏原與飲食提醒` | 工作表名稱去掉編號 |
| `doc_type` | `knowledge` | 搜尋時的篩選條件 |
| `key` | `奶茶` | 該列第一欄的內容 |
| `source` | Excel 檔名 | 追查來源 |
| `sheet` | `08_過敏原與飲食提醒` | 追查來源；聊天伺服器也用它讀取清單 |
| `row` | `2` | Excel 列號 |

### 工作表對應

| 工作表 | `doc_type` | 筆數 |
|---|---|---|
| `00_專案說明` | `guideline` | 6 |
| `01_品牌資訊` | `knowledge` | 6 |
| `02_門市資料` | `knowledge` | 5 |
| `03_菜單商品` | `knowledge` | 12 |
| `04_套餐與加購` | `knowledge` | 5 |
| `05_訂餐與付款` | `knowledge` | 8 |
| `06_外送規則` | `knowledge` | 7 |
| `07_退換貨與客訴` | `knowledge` | 7 |
| `08_過敏原與飲食提醒` | `knowledge` | 6 |
| `09_FAQ` | `knowledge` | 12 |
| `10_客服人設與回答規範` | `guideline` | 10 |
| `11_轉真人條件` | `knowledge` | 6 |
| `12_測試問題集` | 不匯入 | 0 |

搜尋只會找 `knowledge`，請使用 `ingest.search()`，不要直接呼叫 `collection.query()`，否則可能漏掉資料。`10_客服人設與回答規範` 由聊天伺服器直接讀出，放進提示詞。
