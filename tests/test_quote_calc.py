"""Python 版跟網頁版用同一份測資對答案：python -m pytest tests/ 或 python tests/test_quote_calc.py"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from quote_calc import quote  # noqa: E402

ERP = json.loads((ROOT / "backend" / "erp_sample.json").read_text(encoding="utf-8"))
CASES = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))


def check(i, case):
    r = quote(ERP, case["input"])
    e = case["expect"]
    got = {"total": r["total"], "goods": r["goods"], "chargesCur": r["chargesCur"], "charges": r["charges"],
           "dhl": {"kg": r["dhl"]["kg"], "cost": r["dhl"]["cost"]}, "seaMode": r["sea"]["mode"] if r["sea"] else None,
           "marginPct": r["marginPct"], "approval": r["approval"], "incoterm": r["incoterm"],
           "units": [l["unit"] for l in r["lines"]], "pack": r["pack"]}
    for k, v in e.items():
        assert got[k] == v, f"case {i} {k}: python={got[k]} js={v}"


def test_same_as_js():
    for i, c in enumerate(CASES):
        check(i, c)


if __name__ == "__main__":
    test_same_as_js()
    print(f"{len(CASES)} 組測資，Python 和網頁算出來一樣")
