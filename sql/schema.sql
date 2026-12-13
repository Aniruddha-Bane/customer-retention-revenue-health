-- =====================================================================
-- schema.sql: table for the cleaned Online Retail II transactions
-- Database: retail_retention (PostgreSQL 17)
-- Loaded by: python -m src.data.load_to_postgres  (runs this file, then COPY)
-- Grain: one row = one product line on one invoice (sales and cancellations)
-- =====================================================================

DROP VIEW IF EXISTS sales;
DROP TABLE IF EXISTS transactions;

CREATE TABLE transactions (
    invoice          TEXT           NOT NULL,   -- 'C' prefix = cancellation
    stock_code       TEXT           NOT NULL,
    description      TEXT,
    quantity         INTEGER        NOT NULL,   -- negative on cancellations
    invoice_date     TIMESTAMP      NOT NULL,
    unit_price       NUMERIC(12,3)  NOT NULL CHECK (unit_price > 0),  -- 3 dp: some items cost £0.001
    customer_id      TEXT,                      -- NULL = guest / unknown buyer
    country          TEXT           NOT NULL,
    is_cancellation  BOOLEAN        NOT NULL,
    has_customer     BOOLEAN        NOT NULL,
    line_revenue     NUMERIC(14,2)  NOT NULL    -- quantity * unit_price
);

-- Indexes on the columns we filter, join and group by most
CREATE INDEX idx_tx_customer ON transactions (customer_id);
CREATE INDEX idx_tx_date     ON transactions (invoice_date);
CREATE INDEX idx_tx_invoice  ON transactions (invoice);

-- Convenience view: completed sales only (no cancellations)
CREATE VIEW sales AS
SELECT *
FROM transactions
WHERE NOT is_cancellation;
