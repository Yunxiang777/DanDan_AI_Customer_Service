"""把客服 Excel 轉成向量（Ollama bge-m3）並存進 ChromaDB。

匯入／更新：  python ingest.py
試查：        python ingest.py --query "奶茶可以喝嗎"

每一列資料是一筆 document。重複執行會更新既有資料，並刪除 Excel 裡已移除的列。
"""
import argparse
import sys
from functools import lru_cache
from pathlib import Path

import chromadb
import numpy as np
import openpyxl
import requests

EXCEL = Path(__file__).parent / "Dandan_AI_Customer_Service_Practice_Data.xlsx"
OLLAMA_URL = "http://127.0.0.1:11434"  # 用 localhost 在 Windows 上每次會多等約 2 秒
MODEL = "bge-m3"
CHROMA_HOST, CHROMA_PORT = "localhost", 8000
COLLECTION = "dandan_customer_service"

# 測試題含預期答案，放進知識庫會污染搜尋結果
SKIP_SHEETS = {"12_測試問題集"}
# 給 AI 看的規範，不是給顧客的答案；用 doc_type 區分，查詢時可過濾
GUIDELINE_SHEETS = {"00_專案說明", "10_客服人設與回答規範"}


def load_records():
    wb = openpyxl.load_workbook(EXCEL, read_only=True, data_only=True)
    records = []
    for ws in wb:
        if ws.title in SKIP_SHEETS:
            continue
        number, category = ws.title.split("_", 1)
        rows = ws.iter_rows(values_only=True)
        headers = [str(h).strip() for h in next(rows)]
        for row_no, row in enumerate(rows, start=2):
            fields = {h: str(v).strip() for h, v in zip(headers, row) if v is not None}
            if not fields:
                continue
            key = fields[headers[0]]  # 第一欄是代碼或主題，在各工作表內不重複
            body = "\n".join(f"{h}：{v}" for h, v in fields.items())
            records.append({
                "id": f"{number}:{key}",
                "document": f"【{category}】\n{body}",
                "metadata": {
                    "category": category,
                    "doc_type": "guideline" if ws.title in GUIDELINE_SHEETS else "knowledge",
                    "key": key,
                    "source": EXCEL.name,
                    "sheet": ws.title,
                    "row": row_no,
                },
            })
    ids = [r["id"] for r in records]
    duplicates = {i for i in ids if ids.count(i) > 1}
    if duplicates:
        sys.exit(f"第一欄有重複值，無法產生唯一 ID：{sorted(duplicates)}")
    return records


def embed(texts):
    r = requests.post(f"{OLLAMA_URL}/api/embed", json={"model": MODEL, "input": texts}, timeout=600)
    r.raise_for_status()
    return r.json()["embeddings"]


@lru_cache(maxsize=1)  # 建立連線要數秒，同一個程式內重複使用
def get_collection():
    client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
    return client.get_or_create_collection(
        COLLECTION,
        embedding_function=None,  # 向量一律由上面的 embed() 產生
        configuration={"hnsw": {"space": "cosine"}},
        metadata={"embedding_model": MODEL},
    )


def ingest():
    records = load_records()
    vectors = embed([r["document"] for r in records])
    col = get_collection()
    ids = [r["id"] for r in records]
    col.upsert(
        ids=ids,
        documents=[r["document"] for r in records],
        metadatas=[r["metadata"] for r in records],
        embeddings=vectors,
    )
    stale = sorted(set(col.get(include=[])["ids"]) - set(ids))
    if stale:
        col.delete(ids=stale)
    print(f"完成：{COLLECTION} 共 {col.count()} 筆，向量維度 {len(vectors[0])}，移除舊資料 {len(stale)} 筆")


def search(question, n=3):
    """只搜尋可以回答顧客的內容，回傳 [(距離, id, 內容)]，距離越小越相關。

    直接和全部資料比對，不用 collection.query()：它的近似索引會隨機漏掉幾筆，
    讓存在的資料永遠搜不到。資料只有數十到數千筆，全部比對也很快。
    """
    rows = get_collection().get(where={"doc_type": "knowledge"}, include=["embeddings", "documents"])
    if not rows["ids"]:
        return []
    vectors = np.asarray(rows["embeddings"])
    target = np.asarray(embed([question])[0])
    similarity = vectors @ target / (np.linalg.norm(vectors, axis=1) * np.linalg.norm(target))
    best = np.argsort(-similarity, kind="stable")[:n]
    return [(float(1 - similarity[i]), rows["ids"][i], rows["documents"][i]) for i in best]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--query", help="輸入問題，列出最相關的 3 筆")
    args = parser.parse_args()
    if args.query:
        for distance, id_, document in search(args.query):
            print(f"--- {id_}（距離 {distance:.3f}）\n{document}\n")
    else:
        ingest()
