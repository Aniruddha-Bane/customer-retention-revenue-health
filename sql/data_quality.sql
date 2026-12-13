-- =====================================================================
-- data_quality.sql: checks run after loading. Every check should return
-- the "expected" value in its comment; anything else = loading problem.
-- Reference totals come from Python (notebooks/02 and 03).
-- =====================================================================

-- DQ1: Row count matches the cleaned CSV.               expected: 1,021,268
SELECT COUNT(*) AS row_count FROM transactions;

-- DQ2: Date range.                                       expected: 2009-12-01 → 2011-12-09
SELECT MIN(invoice_date) AS first_date, MAX(invoice_date) AS last_date FROM transactions;

-- DQ3: Gross sales and cancellations reconcile with Python.
--      expected: gross ≈ 19,398,208.42, cancelled ≈ -470,809.37
SELECT
    SUM(line_revenue) FILTER (WHERE NOT is_cancellation) AS gross_sales,
    SUM(line_revenue) FILTER (WHERE is_cancellation)     AS cancelled,
    SUM(line_revenue)                                    AS net_revenue
FROM transactions;

-- DQ4: Sign rules: sales positive, cancellations negative.     expected: 0 rows
SELECT invoice, quantity, is_cancellation
FROM transactions
WHERE (is_cancellation AND quantity >= 0)
   OR (NOT is_cancellation AND quantity <= 0);

-- DQ5: Cancellation flag agrees with the 'C' prefix.           expected: 0
SELECT COUNT(*) AS mismatches
FROM transactions
WHERE is_cancellation <> (invoice LIKE 'C%');

-- DQ6: has_customer agrees with customer_id being NULL.         expected: 0
SELECT COUNT(*) AS mismatches
FROM transactions
WHERE has_customer <> (customer_id IS NOT NULL);

-- DQ7: No duplicate lines.  expected: 2 rows. Invoices 554084 and 575335 each have one item
--      entered twice with different description text ("BUNTING , SPOTTY" / "SPOTTY BUNTING").
--      Python removes exact duplicates only (all columns), so these are kept: £552 total, < 0.003% of sales.
SELECT invoice, stock_code, quantity, unit_price, invoice_date, customer_id, COUNT(*) AS copies
FROM transactions
GROUP BY invoice, stock_code, quantity, unit_price, invoice_date, customer_id
HAVING COUNT(*) > 1
LIMIT 10;

-- DQ8: line_revenue = quantity × unit_price (allow 1p rounding).  expected: 0
SELECT COUNT(*) AS bad_revenue
FROM transactions
WHERE ABS(line_revenue - quantity * unit_price) > 0.01;

-- DQ9: Share of lines and gross sales without a customer ID.  expected: ~22% lines, ~13% sales
SELECT
    ROUND(AVG(CASE WHEN has_customer THEN 0 ELSE 1 END) * 100, 1) AS pct_lines_no_customer,
    ROUND(SUM(line_revenue) FILTER (WHERE NOT has_customer AND NOT is_cancellation) * 100.0
          / SUM(line_revenue) FILTER (WHERE NOT is_cancellation), 1) AS pct_gross_no_customer
FROM transactions;

-- DQ10: Each invoice belongs to one customer and one country.  expected: 0 rows
SELECT invoice
FROM transactions
GROUP BY invoice
HAVING COUNT(DISTINCT customer_id) > 1 OR COUNT(DISTINCT country) > 1
LIMIT 10;
