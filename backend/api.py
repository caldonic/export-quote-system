"""報價 API（FastAPI）。網頁把輸入 POST 過來，回傳計算結果；真實上線時網頁改呼叫這支，不再用瀏覽器裡的假資料。

啟動：
    pip install -r requirements.txt
    uvicorn api:app --port 8080            # 沒設 ERP_CONN 時用示範資料

報價紀錄寫在另一個 SQLite 檔（quotes.db），不寫回 ERP。
"""
from __future__ import annotations

import json
import os
import sqlite3
from datetime import date

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

import erp_reader
from quote_calc import quote

app = FastAPI(title="Export Quotation API (demo)")
DB = os.environ.get("QUOTE_DB", "quotes.db")


class Line(BaseModel):
    no: str
    qty: int = Field(gt=0)
    price: float | None = None  # 老闆口頭單價；留空用 ERP 牌價


class QuoteIn(BaseModel):
    customerId: str
    method: str | None = None
    incoterm: str | None = None
    allocate: bool = False
    lines: list[Line]


def erp_for(req: QuoteIn) -> dict:
    if not os.environ.get("ERP_CONN"):
        return erp_reader.load_sample()
    cfg = erp_reader.load_config()
    with erp_reader.connect() as conn:
        return erp_reader.build_erp(conn, cfg, req.customerId, [l.no for l in req.lines])


@app.post("/quotes/preview")
def preview(req: QuoteIn):
    try:
        return quote(erp_for(req), req.model_dump())
    except (LookupError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e))


@app.post("/quotes")
def create(req: QuoteIn):
    result = preview(req)
    with sqlite3.connect(DB) as db:
        db.execute("CREATE TABLE IF NOT EXISTS quotes(id INTEGER PRIMARY KEY, created TEXT, customer TEXT, total REAL, currency TEXT, approval TEXT, body TEXT)")
        cur = db.execute("INSERT INTO quotes(created, customer, total, currency, approval, body) VALUES (?,?,?,?,?,?)",
                         (date.today().isoformat(), req.customerId, result["total"], result["currency"], result["approval"], json.dumps(req.model_dump())))
        no = f"Q{date.today():%y%m}-{cur.lastrowid:04d}"
    return {"no": no, **result}
