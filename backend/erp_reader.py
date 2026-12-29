"""用唯讀帳號從 SQL Server ERP 讀報價需要的資料，組成跟 erp_sample.json 一樣的格式。

- 帳號只給 SELECT 權限，而且只能讀 sql/views.sql 建的幾張檢視表（見 sql/readonly_user.sql）。
- 全部用參數化查詢，不拼字串。
- 運費表、匯率、毛利門檻不在 ERP 裡，放在 config.toml，業務主管自己可以改。
- 連線字串從環境變數 ERP_CONN 讀，不寫進程式。

需要：pip install pyodbc，以及電腦上的 Microsoft ODBC Driver 18 for SQL Server。
"""
from __future__ import annotations

import json
import os
import tomllib
from pathlib import Path

ITEM_SQL = """
SELECT ItemNo, DescEN, DescZH, HsCode, UnitWeightG, PcsPerCarton,
       CartonL, CartonW, CartonH, CartonTareKg,
       StdCostTWD, ListPriceTWD, StockQty, BinLoc, LeadDays, MOQ
FROM   dbo.v_QuoteItem
WHERE  ItemNo IN ({marks});
"""

CUSTOMER_SQL = """
SELECT CustNo, CustNameEN, Country, City, Currency, PriceTier,
       DefaultIncoterm, DefaultShipMethod, DestPort, DhlZone, PaymentTermsEN, ContactEN
FROM   dbo.v_QuoteCustomer
WHERE  CustNo = ?;
"""


def connect():
    import pyodbc  # 只有真的連 ERP 時才需要

    conn = pyodbc.connect(os.environ["ERP_CONN"], readonly=True, timeout=10)
    conn.timeout = 15  # 單次查詢最多 15 秒，避免卡住 ERP
    return conn


def load_config(path: str | Path = "config.toml") -> dict:
    with open(path, "rb") as f:
        return tomllib.load(f)


def read_customer(conn, cust_no: str) -> dict:
    row = conn.cursor().execute(CUSTOMER_SQL, cust_no).fetchone()
    if not row:
        raise LookupError(f"ERP 沒有客戶 {cust_no}")
    return {"id": row.CustNo, "name": row.CustNameEN, "country": row.Country, "city": row.City,
            "currency": row.Currency, "tier": row.PriceTier, "incoterm": row.DefaultIncoterm,
            "method": row.DefaultShipMethod, "port": row.DestPort, "dhlZone": row.DhlZone,
            "payment": row.PaymentTermsEN, "contact": row.ContactEN}


def read_items(conn, item_nos: list[str]) -> list[dict]:
    if not item_nos:
        return []
    sql = ITEM_SQL.format(marks=",".join("?" * len(item_nos)))
    rows = conn.cursor().execute(sql, *item_nos).fetchall()
    return [{"no": r.ItemNo, "en": r.DescEN, "zh": r.DescZH, "hs": r.HsCode, "g": float(r.UnitWeightG),
             "perCtn": int(r.PcsPerCarton), "ctn": [float(r.CartonL), float(r.CartonW), float(r.CartonH)],
             "tare": float(r.CartonTareKg), "cost": float(r.StdCostTWD), "price": float(r.ListPriceTWD),
             "stock": int(r.StockQty), "bin": r.BinLoc, "lead": int(r.LeadDays), "moq": int(r.MOQ)} for r in rows]


def build_erp(conn, cfg: dict, cust_no: str, item_nos: list[str]) -> dict:
    """組成 quote_calc.quote() 要的資料：客戶和料號來自 ERP，其餘來自設定檔。"""
    return {
        "company": cfg["company"], "fx": cfg["fx"], "tiers": cfg["tiers"],
        "customers": [read_customer(conn, cust_no)], "items": read_items(conn, item_nos),
        "dhl": cfg["dhl"], "sea": cfg["sea"], "insurance": cfg["insurance"],
        "approval": cfg["approval"], "validityDays": cfg.get("validityDays", 30),
    }


def load_sample() -> dict:
    """沒有 ERP 連線時讀 erp_sample.json（跟網頁同一份）。"""
    return json.loads((Path(__file__).parent / "erp_sample.json").read_text(encoding="utf-8"))
