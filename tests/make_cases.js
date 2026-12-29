// 產生測資：用網頁的 js/calc.js 算出答案，存成 cases.json，給 Python 版對答案
const fs = require("fs"), path = require("path");
const ERP = require("../js/data.js"), C = require("../js/calc.js");
const L = (no, qty, price) => ({ no, qty, price: price == null ? null : price });
const inputs = [
  { customerId: "C1001", lines: [L("TY-HB-M10x40-88Z", 20000), L("TY-FN-M10-8Z", 20000), L("TY-FW-M10-Z", 40000)] },
  { customerId: "C1002", lines: [L("TY-HB-M8x30-88Z", 30000, 0.0385), L("TY-SC-M6x20-129", 20000), L("TY-TR-M16x1000-48Z", 300)] },
  { customerId: "C1002", incoterm: "CIF", allocate: true, lines: [L("TY-HB-M8x30-88Z", 30000), L("TY-SC-M6x20-129", 20000)] },
  { customerId: "C1003", lines: [L("TY-SC-M8x25-A2", 10000), L("TY-AN-M12x100-A4", 1000), L("TY-HB-M12x50-109B", 5000)] },
  { customerId: "C1004", lines: [L("TY-ST-4.2x19-PH", 20000), L("TY-AN-M12x100-A4", 200)] },
  { customerId: "C1004", method: "dhl", incoterm: "EXW", lines: [L("TY-FW-M10-Z", 10000)] },
  { customerId: "C1005", method: "sea", incoterm: "CFR", lines: [L("TY-TR-M16x1000-48Z", 900), L("TY-HB-M12x50-109B", 9000, 0.11)] },
  { customerId: "C1001", method: "sea", incoterm: "CIF", lines: [L("TY-FW-M10-Z", 150000), L("TY-ST-4.2x19-PH", 220000), L("TY-FN-M10-8Z", 60000), L("TY-SC-M6x20-129", 90000)] }
];
const cases = inputs.map(inp => {
  const r = C.quote(ERP, inp);
  return { input: inp, expect: { total: r.total, goods: r.goods, chargesCur: r.chargesCur, charges: r.charges, pack: r.pack, dhl: { kg: r.dhl.kg, cost: r.dhl.cost }, seaMode: r.sea && r.sea.mode, marginPct: r.marginPct, approval: r.approval, incoterm: r.incoterm, units: r.lines.map(l => l.unit) } };
});
fs.writeFileSync(path.join(__dirname, "cases.json"), JSON.stringify(cases, null, 1));
console.log("wrote", cases.length, "cases");
