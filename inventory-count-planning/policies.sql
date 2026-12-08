-- Fit once on weeks 1-26, before the evaluation window.
CREATE VIEW training AS
SELECT sku, AVG(ABS(physical_units - book_units) * cost_cents) AS mean_gap,
       AVG(book_units * cost_cents) AS mean_value, COUNT(*) AS weeks
FROM audits JOIN items USING (sku)
WHERE week <= 26 GROUP BY sku;

CREATE VIEW priorities AS
SELECT sku,
       ROW_NUMBER() OVER (ORDER BY mean_gap DESC, sku) AS historical_gap,
       ROW_NUMBER() OVER (ORDER BY mean_value DESC, sku) AS stock_value
FROM training;

-- The rotation advances by the weekly count budget and wraps at the roster size.
-- Outcomes are joined only after training ranks are fixed.
CREATE VIEW evaluation AS
SELECT a.week, a.sku, p.historical_gap, p.stock_value,
       ABS(a.physical_units - a.book_units) * i.cost_cents AS gap_cents
FROM audits a JOIN items i USING (sku) JOIN priorities p USING (sku)
WHERE a.week > 26;
