# 外銷報價系統

台岳扣件工業的外銷報價作業。業務選客戶、輸入料號和數量，系統從 ERP 帶出品名、HS Code、重量、包裝和牌價，計算包裝、運費、匯率和貿易條件，產出英文報價單和三張內部單據（報價核准單、備料單、出貨準備單）。

網址：https://caldonic.github.io/export-quote-system/

## 處理的問題

外銷報價原本的做法：業務在 ERP 逐筆查料號的英文品名、HS Code、單支重量和每箱支數，用計算機算箱數、毛重、材積，查 DHL 價目表或問貨代海運費，換算匯率，依 FOB／CIF 決定運費和保險，再用 Word 或 Excel 打報價單，另外填核准單、備料單、出貨準備單。每個人算法不同，毛利偏低時也不容易發現。

## 計算規則

| 項目 | 規則 |
|---|---|
| ERP 資料 | 唯讀帳號查料號的英文品名、HS Code、重量、包裝、成本、牌價、庫存、儲位，以及客戶的幣別、等級折扣、付款條件 |
| 包裝 | 依每箱支數算箱數、淨重、毛重、材積 |
| 運費 | DHL：實重和材積重取大、進位到 0.5 kg、加燃油附加費。海運：併櫃以 W/M 計，貨量大時比較 20 呎整櫃 |
| 貿易條件 | 海運 EXW／FOB／CFR／CIF，快遞 EXW／DAP；依條件決定我方負擔的費用，CIF 加計保險（發票金額 110%） |
| 匯率 | 新台幣成本換算客戶幣別（USD／EUR／JPY），各幣別小數位數不同 |
| 毛利核准 | 逐項和整張單計算毛利；低於 18% 需業務經理核准，低於 10% 需總經理核准 |
| 單據 | 英文 Quotation（可列印成 PDF）、報價核准單、備料單（標示缺料）、出貨準備單（嘜頭、應備文件） |

## 截圖

| 英文報價單 | 出貨準備單 |
|---|---|
| ![英文報價單](screenshots/quotation.png) | ![出貨準備單](screenshots/shipping-prep.png) |

## 功能

- 料號可輸入關鍵字（例：M10、不鏽鋼），只有一筆時直接帶入，多筆時從清單選
- 報價單價空白時帶 ERP 牌價（已扣客戶等級折扣），可改成口頭價
- 「帶入常用品項」依客戶帶出常下的料號和數量
- ERP 查詢紀錄：顯示最近一次送出的參數化 SQL 和回傳欄位
- 海運和 DHL 並列比較，依計費重量建議出貨方式
- 運費可另列一行或分攤進單價
- 匯率可直接修改，金額即時重算
- 報價紀錄保留最近 50 筆，可重新開啟
- 電腦和手機都能用

## 架構

網頁版的資料在 `js/data.js`，結構跟 ERP 檢視表相同。接 ERP 時：

```
業務的瀏覽器 ──► backend/api.py（FastAPI）──► backend/erp_reader.py ──唯讀──► SQL Server ERP
                        │
                        └──► quotes.db（報價紀錄，另外存，不寫回 ERP）
```

- `backend/sql/views.sql`：報價用的兩張檢視表（料號、客戶）。欄位依 ERP 而定（鼎新、正航、SAP B1…）。
- `backend/sql/readonly_user.sql`：只能 SELECT 這兩張檢視表的帳號，不能新增、修改、刪除。
- `backend/erp_reader.py`：pyodbc 參數化查詢，連線字串放環境變數 `ERP_CONN`，查詢逾時 15 秒。
- `backend/quote_calc.py`：計算規則的 Python 版，跟 `js/calc.js` 用同一份測資對答案。
- `backend/config.example.toml`：運費表、匯率、毛利門檻等 ERP 沒有的資料。檔內的費率和匯率是範例值，使用時換成公司的合約價和當期匯率。

```bash
cd backend
pip install -r requirements.txt
uvicorn api:app --port 8080       # 沒設 ERP_CONN 時讀 erp_sample.json
```

## 測試

```bash
node --test                           # 計算規則：條件、計費重、整櫃、核准門檻、運費分攤
node tests/make_cases.js              # 用 js/calc.js 產生 8 組測資
python tests/test_quote_calc.py       # Python 版和網頁版答案要一致
```

## 技術

HTML／CSS／JavaScript（無框架）・Python・FastAPI・pyodbc・SQL Server

報價單用瀏覽器「列印 → 另存為 PDF」輸出，系統不寄信。
