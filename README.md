# 外銷自動報價系統（示範）

> 老闆說一個價，英文報價單和內部單據自己生出來。

**線上示範：** https://caldonic.github.io/export-quote-system/
（示範作品：公司「台岳扣件工業」、客戶、料號、價格、運費和匯率都是虛構的。）

## 老闆遇到的問題

做外銷的工廠，報一張價常常要這樣：

1. 老闆口頭說「這個客戶 M10 螺絲給 0.04 美金」。
2. 業務打開 ERP，一個一個查料號的英文品名、HS Code、單支重量、一箱裝幾支。
3. 拿計算機算箱數、毛重、材積，再去翻 DHL 價目表或問貨代海運費。
4. 換算匯率，看是 FOB 還是 CIF，決定運費、保險要不要算進去。
5. 用 Word 或 Excel 打英文報價單，再另外填報價核准單、備料單、出貨準備單。

一張報價要半小時以上，而且每個人算法不一樣，毛利太低也沒人發現。

## 這個系統怎麼解決

業務只要選客戶、輸入料號和數量；老闆有口頭價就填，沒有就帶 ERP 牌價。其他全部自動：

| 步驟 | 系統做的事 |
|---|---|
| 查 ERP | 用**唯讀帳號**查料號的英文品名、HS Code、重量、包裝、成本、牌價、庫存、儲位，以及客戶的幣別、等級折扣、付款條件 |
| 算包裝 | 依每箱支數算箱數、淨重、毛重、材積 |
| 算運費 | DHL：實重和材積重取大、進位到 0.5 kg、加燃油附加費。海運：併櫃算 W/M，貨量大時自動比較 20 呎整櫃 |
| 貿易條件 | EXW／FOB／CFR／CIF（海運）、EXW／DAP（快遞），自動決定哪些費用由我方負擔，CIF 自動算保險（110%） |
| 匯率 | 新台幣成本換成客戶幣別（USD／EUR／JPY），各幣別小數位數不同 |
| 毛利把關 | 每一項和整張單的毛利，低於 18% 要業務經理核准、低於 10% 要總經理核准 |
| 產出單據 | 英文 Quotation（可列印成 PDF）、報價核准單、備料單（缺料提醒）、出貨準備單（嘜頭、要準備的文件） |

## 截圖

| 英文報價單 | 出貨準備單 |
|---|---|
| ![英文報價單](screenshots/quotation.png) | ![出貨準備單](screenshots/shipping-prep.png) |

## 功能

- 料號可以打關鍵字（例如「M10」「不鏽鋼」），只找到一筆就自動帶入，多筆會請你從清單選
- 「看系統怎麼查 ERP」：顯示送到 ERP 的參數化 SQL 和回傳資料
- 海運和 DHL 並排比較，依計費重量建議走哪一種
- 運費可以「另列一行」或「分攤進單價」
- 匯率可以直接改，金額即時重算
- 報價紀錄存在瀏覽器，可以重新開啟
- 手機和電腦都能用；不彈出視窗

## 真實上線時怎麼接 ERP

網頁裡的資料是 `js/data.js` 的假資料。實際做給工廠時：

```
業務的瀏覽器 ──► backend/api.py（FastAPI）──► backend/erp_reader.py ──唯讀──► SQL Server ERP
                        │
                        └──► quotes.db（報價紀錄，另外存，不寫回 ERP）
```

- `backend/sql/views.sql`：報價用的兩張檢視表（料號、客戶）。實際欄位依 ERP 而定（鼎新、正航、SAP B1…）。
- `backend/sql/readonly_user.sql`：建一個只能 SELECT 這兩張檢視表的帳號，不能新增、修改、刪除。
- `backend/erp_reader.py`：pyodbc 參數化查詢，連線字串放環境變數 `ERP_CONN`，查詢逾時 15 秒，不拖慢 ERP。
- `backend/quote_calc.py`：計算規則的 Python 版，跟網頁的 `js/calc.js` 用同一份測資對答案。
- `backend/config.example.toml`：運費表、匯率、毛利門檻等 ERP 沒有的資料，業務主管自己可以改。

```bash
cd backend
pip install -r requirements.txt
uvicorn api:app --port 8080       # 沒設 ERP_CONN 時用示範資料
```

## 測試

```bash
node --test tests/calc.test.js        # 計算規則：條件、計費重、整櫃、核准門檻、運費分攤
node tests/make_cases.js              # 用網頁版產生 8 組測資
python tests/test_quote_calc.py       # Python 版跟網頁版答案要一模一樣
```

## 技術

HTML／CSS／JavaScript（無框架，GitHub Pages 直接放）・Python・FastAPI・pyodbc・SQL Server

## 說明

- 這是示範作品，DHL 和海運費率是虛構的示範值，不是 DHL 或任何貨代的真實價格。實際專案會用客戶自己的合約價目表，或串 DHL 的報價 API。
- 沒有寄信、沒有真的連 ERP；報價單用瀏覽器「列印 → 另存為 PDF」。

---
設計與製作：Joseph｜全端工程師，平常開發製造業的內部系統與 ERP 資料串接
