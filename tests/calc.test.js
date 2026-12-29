// node --test tests/：檢查計算規則本身合理
const test = require("node:test"), assert = require("node:assert");
const ERP = require("../js/data.js"), C = require("../js/calc.js");
const q = (inp) => C.quote(ERP, inp);

test("FOB 只含台灣端費用，CFR 再加海運費，CIF 再加保險", () => {
  const base = { customerId: "C1002", method: "sea", lines: [{ no: "TY-HB-M8x30-88Z", qty: 30000 }] };
  const fob = q({ ...base, incoterm: "FOB" }), cfr = q({ ...base, incoterm: "CFR" }), cif = q({ ...base, incoterm: "CIF" });
  assert.ok(fob.charges.origin > 0 && fob.charges.freight === 0);
  assert.ok(cfr.charges.freight > 0 && cfr.total > fob.total);
  assert.ok(cif.charges.insurance >= ERP.insurance.minTwd && cif.total > cfr.total);
  assert.equal(q({ ...base, incoterm: "EXW" }).chargesCur, 0);
});

test("快遞不能選 FOB，會自動改成 DAP 並提醒", () => {
  const r = q({ customerId: "C1004", method: "dhl", incoterm: "FOB", lines: [{ no: "TY-FW-M10-Z", qty: 10000 }] });
  assert.equal(r.incoterm, "DAP");
  assert.ok(r.warnings.some(w => w.includes("FOB")));
});

test("DHL 計費重取實重和材積重的大者，進位到 0.5 kg", () => {
  assert.equal(C.ceilHalf(10.01), 10.5);
  const r = q({ customerId: "C1004", method: "dhl", lines: [{ no: "TY-TR-M16x1000-48Z", qty: 10 }] });
  // 一箱 104x12x12 cm = 2.9952 材積 kg，實重 12.5+0.4 = 12.9 kg
  assert.equal(r.dhl.kg, 13);
});

test("貨量大到併櫃比整櫃貴時，自動改走 20 呎整櫃", () => {
  const r = q({ customerId: "C1003", lines: [{ no: "TY-TR-M16x1000-48Z", qty: 15000 }] });
  assert.equal(r.sea.mode, "FCL");
  assert.equal(r.sea.containers, 1);
  assert.ok(r.sea.ocean + r.sea.origin < r.sea.alt.ocean + r.sea.alt.origin);
  const small = q({ customerId: "C1003", lines: [{ no: "TY-TR-M16x1000-48Z", qty: 300 }] });
  assert.equal(small.sea.mode, "LCL");
});

test("老闆口頭價低於門檻要升級核准", () => {
  const ok = q({ customerId: "C1003", lines: [{ no: "TY-SC-M8x25-A2", qty: 10000 }] });
  const low = q({ customerId: "C1003", lines: [{ no: "TY-SC-M8x25-A2", qty: 10000, price: 12.5 }] });
  assert.equal(ok.approval, "none");
  assert.equal(low.approval, "gm");
});

test("運費分攤進單價時，總額跟另列差不到一個單位", () => {
  const sep = q({ customerId: "C1002", incoterm: "CIF", lines: [{ no: "TY-HB-M8x30-88Z", qty: 30000 }, { no: "TY-SC-M6x20-129", qty: 20000 }] });
  const alo = q({ customerId: "C1002", incoterm: "CIF", allocate: true, lines: [{ no: "TY-HB-M8x30-88Z", qty: 30000 }, { no: "TY-SC-M6x20-129", qty: 20000 }] });
  assert.ok(Math.abs(sep.total - alo.total) < 5, sep.total + " vs " + alo.total);
});
