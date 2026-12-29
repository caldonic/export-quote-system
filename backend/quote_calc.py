"""報價計算（Python 版）。

跟網頁的 js/calc.js 是同一套規則，tests/ 會用同一份測資驗算兩邊答案一樣。
真實上線時，ERP 資料改由 erp_reader.py 從 SQL Server 唯讀讀取，這裡不用改。
"""
from __future__ import annotations

import math
import sys
from typing import Any

DEC = {"USD": {"unit": 4, "amt": 2}, "EUR": {"unit": 4, "amt": 2}, "JPY": {"unit": 2, "amt": 0}}
SEA_TERMS = ["EXW", "FOB", "CFR", "CIF"]
DHL_TERMS = ["EXW", "DAP"]
EPS = sys.float_info.epsilon


def jround(v: float, d: int = 0) -> float:
    """跟 JavaScript 的 Math.round 一樣（.5 一律進位），避免兩邊差一分錢。"""
    p = 10 ** d
    return math.floor((v + EPS) * p + 0.5) / p


def ceil_half(kg: float) -> float:
    return math.ceil(kg * 2 - 1e-9) / 2


def dhl_cost(erp: dict, zone: int, kg: float) -> int:
    z = erp["dhl"]["zones"].get(str(zone)) or erp["dhl"]["zones"].get(zone)
    if not z or kg <= 0:
        return 0
    if kg <= 30:
        base = z[0] + max(0, (kg - 0.5) / 0.5) * z[1]
    else:
        base = z[0] + 59 * z[1] + math.ceil(kg - 30 - 1e-9) * z[2]
    return int(jround(base * (1 + erp["dhl"]["fuelPct"] / 100)))


def pack_lines(erp: dict, lines: list[dict]) -> dict:
    out = {"cartons": 0, "nw": 0.0, "gw": 0.0, "cbm": 0.0, "dhlKg": 0.0}
    for l in lines:
        it = l["item"]
        c = math.ceil(l["qty"] / it["perCtn"])
        nw = l["qty"] * it["g"] / 1000
        gw = nw + c * it["tare"]
        vol = it["ctn"][0] * it["ctn"][1] * it["ctn"][2]
        per_ctn = gw / c if c else 0
        vol_kg = vol / erp["dhl"]["divisor"]
        l.update(cartons=c, nw=nw, gw=gw, cbm=c * vol / 1e6)
        out["cartons"] += c
        out["nw"] += nw
        out["gw"] += gw
        out["cbm"] += l["cbm"]
        out["dhlKg"] += c * max(per_ctn, vol_kg)
    out["nw"] = jround(out["nw"], 2)
    out["gw"] = jround(out["gw"], 2)
    out["cbm"] = jround(out["cbm"], 3)
    out["dhlKg"] = ceil_half(out["dhlKg"])
    return out


def sea_cost(erp: dict, port: str, pack: dict, usd: float) -> dict | None:
    p = erp["sea"]["ports"].get(port)
    if not p:
        return None
    s = erp["sea"]
    wm = jround(max(pack["cbm"], pack["gw"] / 1000, s["minWM"]), 3)
    lcl = {"mode": "LCL", "wm": wm,
           "ocean": jround(wm * p["lcl"] * usd),
           "origin": jround(s["lclOrigin"]["trucking"] + s["lclOrigin"]["thcPerWM"] * wm + s["lclOrigin"]["doc"] + s["lclOrigin"]["customs"])}
    n = max(1, math.ceil(pack["cbm"] / s["fcl20Cbm"] - 1e-9), math.ceil(pack["gw"] / s["fcl20Kg"] - 1e-9))
    fcl = {"mode": "FCL", "containers": n,
           "ocean": jround(n * p["fcl20"] * usd),
           "origin": jround(n * (s["fclOrigin"]["trucking"] + s["fclOrigin"]["thcPerCtnr"]) + s["fclOrigin"]["doc"] + s["fclOrigin"]["customs"])}
    pick = fcl if (fcl["ocean"] + fcl["origin"]) < (lcl["ocean"] + lcl["origin"]) else lcl
    pick["transit"] = p["transit"]
    return pick


def quote(erp: dict, inp: dict) -> dict[str, Any]:
    cust = next((c for c in erp["customers"] if c["id"] == inp["customerId"]), None)
    if not cust:
        raise ValueError(f"找不到客戶 {inp['customerId']}")
    cur = cust["currency"]
    dec = DEC[cur]
    fx = {**erp["fx"], **(inp.get("fx") or {})}
    rate, usd = fx[cur], fx["USD"]
    disc = erp["tiers"].get(cust["tier"], 0)
    method = inp.get("method") or cust["method"]
    terms = DHL_TERMS if method == "dhl" else SEA_TERMS
    incoterm = inp.get("incoterm") or cust["incoterm"]
    warnings: list[str] = []
    if incoterm not in terms:
        warnings.append(f"{incoterm} 不適用，已改成 {terms[-1]}")
        incoterm = terms[-1]

    lines = []
    for l in inp.get("lines", []):
        if not l.get("no") or not l.get("qty") or l["qty"] <= 0:
            continue
        it = next((i for i in erp["items"] if i["no"] == l["no"]), None)
        if not it:
            raise ValueError(f"ERP 沒有料號 {l['no']}")
        list_unit = jround(it["price"] * (1 - disc) / rate, dec["unit"])
        unit = jround(float(l["price"]), dec["unit"]) if l.get("price") not in (None, "") else list_unit
        amount = jround(unit * l["qty"], dec["amt"])
        sales_twd, cost_twd = amount * rate, it["cost"] * l["qty"]
        line = {"no": it["no"], "item": it, "qty": l["qty"], "listUnit": list_unit, "unit": unit, "amount": amount,
                "salesTwd": jround(sales_twd), "costTwd": jround(cost_twd),
                "marginPct": jround((sales_twd - cost_twd) / sales_twd * 100, 1) if sales_twd else 0,
                "shortage": max(0, l["qty"] - it["stock"])}
        if l["qty"] < it["moq"]:
            warnings.append(f"{it['no']} 數量低於最小訂購量 {it['moq']:,} 支")
        if line["shortage"]:
            warnings.append(f"{it['no']} 庫存不足，差 {line['shortage']:,} 支，需排生產")
        if sales_twd < cost_twd:
            warnings.append(f"{it['no']} 單價低於成本")
        lines.append(line)

    pack = pack_lines(erp, lines)
    dhl = {"kg": pack["dhlKg"], "cost": dhl_cost(erp, cust["dhlZone"], pack["dhlKg"])}
    sea = sea_cost(erp, cust["port"], pack, usd)

    goods = jround(sum(l["amount"] for l in lines), dec["amt"])
    goods_twd = goods * rate
    cost_twd = sum(l["costTwd"] for l in lines)
    charges = {"origin": 0, "freight": 0, "insurance": 0}
    if method == "dhl":
        if incoterm == "DAP":
            charges["freight"] = dhl["cost"]
    elif sea:
        if incoterm != "EXW":
            charges["origin"] = sea["origin"]
        if incoterm in ("CFR", "CIF"):
            charges["freight"] = sea["ocean"]
        if incoterm == "CIF":
            insured = (goods_twd + sea["origin"] + sea["ocean"]) * erp["insurance"]["upliftPct"] / 100
            charges["insurance"] = max(erp["insurance"]["minTwd"], jround(insured * erp["insurance"]["pct"] / 100))
    charges_twd = charges["origin"] + charges["freight"] + charges["insurance"]
    charges_cur = jround(charges_twd / rate, dec["amt"])

    if inp.get("allocate") and charges_cur > 0 and goods > 0:
        for l in lines:
            l["unit"] = jround(l["unit"] + charges_cur * (l["amount"] / goods) / l["qty"], dec["unit"])
            l["amount"] = jround(l["unit"] * l["qty"], dec["amt"])
        goods = jround(sum(l["amount"] for l in lines), dec["amt"])
    freight_line = 0 if inp.get("allocate") else charges_cur
    total = jround(goods + freight_line, dec["amt"])
    margin = jround((goods_twd - cost_twd) / goods_twd * 100, 1) if goods_twd else 0
    min_line = min((l["marginPct"] for l in lines), default=100)
    worst = min(margin, min_line)
    approval = "gm" if worst < erp["approval"]["gmBelowPct"] else "manager" if worst < erp["approval"]["managerBelowPct"] else "none"
    return {"currency": cur, "incoterm": incoterm, "method": method, "pack": pack, "dhl": dhl, "sea": sea,
            "goods": goods, "charges": charges, "chargesCur": charges_cur, "total": total,
            "marginPct": margin, "approval": approval, "warnings": warnings,
            "lines": [{k: v for k, v in l.items() if k != "item"} for l in lines]}
