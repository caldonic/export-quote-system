-- 報價用的唯讀檢視表。實際欄位名稱要看客戶用哪一套 ERP（鼎新、正航、SAP B1…），
-- 這裡用通用名稱示範：料號主檔 + 包裝規格 + 價格 + 庫存。
CREATE OR ALTER VIEW dbo.v_QuoteItem AS
SELECT  i.ItemNo,
        i.DescEN, i.DescZH, i.HsCode,
        i.UnitWeightG,
        p.PcsPerCarton, p.CartonL, p.CartonW, p.CartonH, p.CartonTareKg,
        c.StdCostTWD,
        pr.ListPriceTWD,
        ISNULL(s.StockQty, 0) AS StockQty,
        s.BinLoc,
        i.LeadDays, i.MOQ
FROM    dbo.Item          AS i
JOIN    dbo.ItemPacking   AS p  ON p.ItemNo = i.ItemNo
JOIN    dbo.ItemCost      AS c  ON c.ItemNo = i.ItemNo AND c.IsCurrent = 1
JOIN    dbo.PriceList     AS pr ON pr.ItemNo = i.ItemNo AND pr.PriceListCode = 'EXPORT'
LEFT JOIN (SELECT ItemNo, SUM(Qty) AS StockQty, MIN(BinLoc) AS BinLoc
           FROM dbo.Inventory WHERE WarehouseCode = 'FG' GROUP BY ItemNo) AS s ON s.ItemNo = i.ItemNo
WHERE   i.IsActive = 1;
GO

CREATE OR ALTER VIEW dbo.v_QuoteCustomer AS
SELECT  c.CustNo, c.CustNameEN, c.Country, c.City, c.Currency, c.PriceTier,
        c.DefaultIncoterm, c.DefaultShipMethod, c.DestPort, c.DhlZone,
        c.PaymentTermsEN, c.ContactEN
FROM    dbo.Customer AS c
WHERE   c.IsExport = 1 AND c.IsActive = 1;
GO
