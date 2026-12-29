-- 建一個只能讀報價檢視表的帳號（由客戶的 IT 或 DBA 執行，示範用名稱）
-- 帳號只看得到下面兩張檢視表，看不到 ERP 其他資料表，也不能新增、修改、刪除。
CREATE LOGIN quote_reader WITH PASSWORD = '<<由 IT 設定的強密碼>>', CHECK_POLICY = ON;
GO
USE [ERP_DB];   -- 換成實際的 ERP 資料庫名稱
GO
CREATE USER quote_reader FOR LOGIN quote_reader;
GRANT SELECT ON dbo.v_QuoteItem     TO quote_reader;
GRANT SELECT ON dbo.v_QuoteCustomer TO quote_reader;
DENY INSERT, UPDATE, DELETE, EXECUTE ON SCHEMA::dbo TO quote_reader;
GO
