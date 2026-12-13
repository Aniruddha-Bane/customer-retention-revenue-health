-- =====================================================================
-- business_analysis.sql: each query answers one business question from
-- docs/business_problem.md (Q1–Q7). Run against database retail_retention.
--
-- Conventions
--   net revenue  = sales + cancellations (cancellation lines are negative)
--   customer-level questions use only rows with a customer_id
--   snapshot ("today") = 2011-12-10, the day after the last invoice
--   lapsed customer = no purchase for > 148 days (90th pct of purchase gaps, Q4a)
-- =====================================================================


-- ─────────────────────────────────────────────────────────────────────
-- Q1a · How are revenue, orders and active customers trending each month?
-- Skills: DATE_TRUNC, aggregate FILTER, COUNT DISTINCT, GROUP BY / ORDER BY
-- ─────────────────────────────────────────────────────────────────────
SELECT
    DATE_TRUNC('month', invoice_date)::date                         AS month,
    ROUND(SUM(line_revenue) FILTER (WHERE NOT is_cancellation), 0)  AS gross_sales,
    ROUND(SUM(line_revenue), 0)                                     AS net_revenue,
    COUNT(DISTINCT invoice) FILTER (WHERE NOT is_cancellation)      AS orders,
    COUNT(DISTINCT customer_id) FILTER (WHERE NOT is_cancellation)  AS active_customers,
    ROUND(SUM(line_revenue) FILTER (WHERE NOT is_cancellation)
          / COUNT(DISTINCT invoice) FILTER (WHERE NOT is_cancellation), 2) AS avg_order_value
FROM transactions
GROUP BY 1
ORDER BY 1;


-- ─────────────────────────────────────────────────────────────────────
-- Q1b · Is monthly growth coming from new or returning customers?
-- Skills: CTE, window MIN() OVER (PARTITION BY), CASE, conditional aggregation
-- ─────────────────────────────────────────────────────────────────────
WITH customer_months AS (
    SELECT DISTINCT
        customer_id,
        DATE_TRUNC('month', invoice_date)::date AS month
    FROM sales
    WHERE has_customer
),
labelled AS (
    SELECT
        month,
        CASE WHEN month = MIN(month) OVER (PARTITION BY customer_id)
             THEN 'new' ELSE 'returning' END AS customer_type
    FROM customer_months
)
SELECT
    month,
    COUNT(*) FILTER (WHERE customer_type = 'new')       AS new_customers,
    COUNT(*) FILTER (WHERE customer_type = 'returning') AS returning_customers,
    ROUND(100.0 * COUNT(*) FILTER (WHERE customer_type = 'returning') / COUNT(*), 1) AS pct_returning
FROM labelled
GROUP BY month
ORDER BY month;


-- ─────────────────────────────────────────────────────────────────────
-- Q1c · Jan–Nov 2011 vs Jan–Nov 2010: what grew and what shrank?
-- (December excluded because Dec 2011 is a partial month.)
-- Skills: CTE, EXTRACT, conditional aggregation, percentage change
-- ─────────────────────────────────────────────────────────────────────
WITH first_purchase AS (
    SELECT customer_id, MIN(invoice_date) AS first_date
    FROM sales
    WHERE has_customer
    GROUP BY customer_id
),
yearly AS (
    SELECT
        EXTRACT(YEAR FROM t.invoice_date)::int AS yr,
        SUM(t.line_revenue)                                                   AS net_revenue,
        COUNT(DISTINCT t.invoice) FILTER (WHERE NOT t.is_cancellation)        AS orders,
        -- New customers compared Jul–Nov only: the data starts Dec 2009, so in early 2010
        -- many long-standing customers look "new" simply because their history is missing.
        COUNT(DISTINCT f.customer_id) FILTER (
            WHERE DATE_TRUNC('month', f.first_date) = DATE_TRUNC('month', t.invoice_date)
              AND EXTRACT(MONTH FROM t.invoice_date) BETWEEN 7 AND 11)    AS new_customers_jul_nov
    FROM transactions t
    LEFT JOIN first_purchase f ON f.customer_id = t.customer_id
    WHERE EXTRACT(MONTH FROM t.invoice_date) BETWEEN 1 AND 11
      AND EXTRACT(YEAR FROM t.invoice_date) IN (2010, 2011)
    GROUP BY 1
)
SELECT
    y11.net_revenue  AS net_revenue_2011,  y10.net_revenue  AS net_revenue_2010,
    ROUND(100.0 * (y11.net_revenue / y10.net_revenue - 1), 1)                 AS revenue_change_pct,
    y11.orders AS orders_2011, y10.orders AS orders_2010,
    y11.new_customers_jul_nov AS new_customers_jul_nov_2011, y10.new_customers_jul_nov AS new_customers_jul_nov_2010,
    ROUND(100.0 * (y11.new_customers_jul_nov::numeric / y10.new_customers_jul_nov - 1), 1) AS new_customer_change_pct
FROM yearly y11
JOIN yearly y10 ON y11.yr = 2011 AND y10.yr = 2010;


-- ─────────────────────────────────────────────────────────────────────
-- Q2 · Cohort retention: of customers who first bought in month X,
--      what % bought again 1, 2, 3, 6 and 12 months later?
-- Skills: multiple CTEs, JOIN, date arithmetic, FILTER, NULLIF
-- ─────────────────────────────────────────────────────────────────────
WITH activity AS (
    SELECT DISTINCT customer_id, DATE_TRUNC('month', invoice_date)::date AS month
    FROM sales
    WHERE has_customer
),
cohorts AS (
    SELECT customer_id, MIN(month) AS cohort_month
    FROM activity
    GROUP BY customer_id
),
aged AS (
    SELECT
        c.cohort_month,
        a.customer_id,
        (EXTRACT(YEAR FROM a.month) - EXTRACT(YEAR FROM c.cohort_month)) * 12
          + (EXTRACT(MONTH FROM a.month) - EXTRACT(MONTH FROM c.cohort_month)) AS months_since_first
    FROM activity a
    JOIN cohorts c USING (customer_id)
)
SELECT
    cohort_month,
    COUNT(*) FILTER (WHERE months_since_first = 0) AS cohort_size,
    ROUND(100.0 * COUNT(*) FILTER (WHERE months_since_first = 1)  / COUNT(*) FILTER (WHERE months_since_first = 0), 1) AS m1_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE months_since_first = 2)  / COUNT(*) FILTER (WHERE months_since_first = 0), 1) AS m2_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE months_since_first = 3)  / COUNT(*) FILTER (WHERE months_since_first = 0), 1) AS m3_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE months_since_first = 6)  / COUNT(*) FILTER (WHERE months_since_first = 0), 1) AS m6_pct,
    ROUND(100.0 * COUNT(*) FILTER (WHERE months_since_first = 12) / COUNT(*) FILTER (WHERE months_since_first = 0), 1) AS m12_pct
FROM aged
GROUP BY cohort_month
ORDER BY cohort_month;


-- ─────────────────────────────────────────────────────────────────────
-- Q4a · How long do customers normally wait between purchases?
--       (This sets the 'lapsed' threshold instead of guessing one.)
-- Skills: LAG() window function, PERCENTILE_CONT (ordered-set aggregate)
-- ─────────────────────────────────────────────────────────────────────
WITH purchase_days AS (
    SELECT DISTINCT customer_id, invoice_date::date AS day
    FROM sales
    WHERE has_customer
),
gaps AS (
    SELECT day - LAG(day) OVER (PARTITION BY customer_id ORDER BY day) AS gap_days
    FROM purchase_days
)
SELECT
    COUNT(gap_days)                                                AS repeat_purchases,
    PERCENTILE_CONT(0.5)  WITHIN GROUP (ORDER BY gap_days)         AS median_gap,
    PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY gap_days)         AS p75_gap,
    PERCENTILE_CONT(0.9)  WITHIN GROUP (ORDER BY gap_days)         AS p90_gap   -- expected ≈ 148
FROM gaps
WHERE gap_days IS NOT NULL;


-- ─────────────────────────────────────────────────────────────────────
-- Q3 · RFM segmentation: which segments hold the revenue?
-- Skills: CTE chain, NTILE() window function, CASE segmentation, window SUM() for shares
-- Note: NTILE breaks ties by customer_id, pandas by row order, so a few
--       customers near quintile edges can land in a neighbouring score.
-- ─────────────────────────────────────────────────────────────────────
WITH customer_base AS (
    SELECT
        customer_id,
        DATE '2011-12-10' - MAX(invoice_date) FILTER (WHERE NOT is_cancellation)::date AS recency_days,
        COUNT(DISTINCT invoice) FILTER (WHERE NOT is_cancellation)                    AS frequency,
        SUM(line_revenue)                                                             AS monetary
    FROM transactions
    WHERE has_customer
    GROUP BY customer_id
    HAVING SUM(line_revenue) > 0                                  -- exclude net-negative customers
       AND COUNT(*) FILTER (WHERE NOT is_cancellation) > 0
),
scored AS (
    SELECT *,
        NTILE(5) OVER (ORDER BY recency_days DESC, customer_id) AS r_score,  -- 5 = most recent
        NTILE(5) OVER (ORDER BY frequency, customer_id)         AS f_score,  -- 5 = most frequent
        NTILE(5) OVER (ORDER BY monetary, customer_id)          AS m_score
    FROM customer_base
),
segmented AS (
    SELECT *,
        CASE
            WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
            WHEN r_score >= 3 AND f_score >= 4 THEN 'Loyal'
            WHEN r_score >= 4 AND f_score >= 2 THEN 'Potential Loyalists'
            WHEN r_score >= 4 AND f_score = 1  THEN 'New Customers'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'
            WHEN r_score <= 2                  THEN 'Hibernating / Lost'
            ELSE 'Need Attention'
        END AS segment
    FROM scored
)
SELECT
    segment,
    COUNT(*)                                                      AS customers,
    ROUND(SUM(monetary), 0)                                       AS revenue,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)            AS pct_customers,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 1)  AS pct_revenue,
    ROUND(AVG(recency_days), 0)                                   AS avg_recency_days,
    ROUND(AVG(frequency), 1)                                      AS avg_orders
FROM segmented
GROUP BY segment
ORDER BY revenue DESC;


-- ─────────────────────────────────────────────────────────────────────
-- Q4b · Revenue at risk: how much of the last 12 months' revenue came from
--       customers who are now lapsed (no purchase in > 148 days)?
-- Skills: CTEs, INTERVAL date arithmetic, CASE inside aggregates
-- ─────────────────────────────────────────────────────────────────────
WITH net_positive AS (    -- same rule as the RFM: drop customers whose cancellations equal or exceed purchases
    SELECT customer_id
    FROM transactions
    WHERE has_customer
    GROUP BY customer_id
    HAVING SUM(line_revenue) > 0
),
last_purchase AS (
    SELECT s.customer_id, MAX(s.invoice_date) AS last_date   -- timestamp; compared as a date below
    FROM sales s
    JOIN net_positive USING (customer_id)
    WHERE s.has_customer
    GROUP BY s.customer_id
),
revenue_12m AS (
    SELECT customer_id, SUM(line_revenue) AS revenue_12m
    FROM transactions
    WHERE has_customer
      AND invoice_date >= DATE '2011-12-10' - INTERVAL '12 months'
    GROUP BY customer_id
)
SELECT
    COUNT(*) FILTER (WHERE lp.last_date::date < DATE '2011-12-10' - 148
                       AND r.revenue_12m > 0)                                AS lapsed_customers,
    ROUND(SUM(r.revenue_12m) FILTER (WHERE lp.last_date::date < DATE '2011-12-10' - 148
                                       AND r.revenue_12m > 0), 0)            AS revenue_at_risk,
    ROUND(SUM(r.revenue_12m), 0)                                             AS customer_revenue_12m,
    ROUND(100.0 * SUM(r.revenue_12m) FILTER (WHERE lp.last_date::date < DATE '2011-12-10' - 148
                                               AND r.revenue_12m > 0)
          / SUM(r.revenue_12m), 1)                                           AS pct_at_risk
FROM revenue_12m r
LEFT JOIN last_purchase lp USING (customer_id);   -- LEFT: the denominator keeps every customer's 12-month revenue


-- ─────────────────────────────────────────────────────────────────────
-- Q4c · Which lapsed customers should the CRM team call first?
--       (Top 20 by lifetime revenue, with how long they've been silent.)
-- Skills: subquery in FROM, ORDER BY + LIMIT
-- ─────────────────────────────────────────────────────────────────────
SELECT customer_id, country, lifetime_revenue, orders, days_since_last_order
FROM (
    SELECT
        customer_id,
        MODE() WITHIN GROUP (ORDER BY country)                              AS country,
        ROUND(SUM(line_revenue), 0)                                         AS lifetime_revenue,
        COUNT(DISTINCT invoice) FILTER (WHERE NOT is_cancellation)          AS orders,
        DATE '2011-12-10' - MAX(invoice_date) FILTER (WHERE NOT is_cancellation)::date AS days_since_last_order
    FROM transactions
    WHERE has_customer
    GROUP BY customer_id
) c
WHERE days_since_last_order > 148
ORDER BY lifetime_revenue DESC
LIMIT 20;


-- ─────────────────────────────────────────────────────────────────────
-- Q5a · Revenue leakage: what share of gross sales is cancelled, by country?
-- Skills: GROUP BY + HAVING, FILTER, ratio calculation
-- ─────────────────────────────────────────────────────────────────────
SELECT
    country,
    ROUND(SUM(line_revenue) FILTER (WHERE NOT is_cancellation), 0)   AS gross_sales,
    ROUND(-SUM(line_revenue) FILTER (WHERE is_cancellation), 0)      AS cancelled,
    ROUND(100.0 * -SUM(line_revenue) FILTER (WHERE is_cancellation)
          / SUM(line_revenue) FILTER (WHERE NOT is_cancellation), 2) AS leakage_pct,
    COUNT(DISTINCT customer_id) FILTER (WHERE is_cancellation)       AS cancelling_customers
FROM transactions
GROUP BY country
HAVING SUM(line_revenue) FILTER (WHERE NOT is_cancellation) > 50000
ORDER BY leakage_pct DESC;


-- ─────────────────────────────────────────────────────────────────────
-- Q5b · Which products lose the most value to cancellations?
-- Skills: CTE, MODE() for the most common description, HAVING
-- ─────────────────────────────────────────────────────────────────────
WITH product_leakage AS (
    SELECT
        stock_code,
        MODE() WITHIN GROUP (ORDER BY description)                   AS description,
        SUM(line_revenue) FILTER (WHERE NOT is_cancellation)         AS gross_sales,
        -SUM(line_revenue) FILTER (WHERE is_cancellation)            AS cancelled
    FROM transactions
    GROUP BY stock_code
    HAVING SUM(line_revenue) FILTER (WHERE is_cancellation) IS NOT NULL
)
SELECT
    stock_code, description,
    ROUND(gross_sales, 0) AS gross_sales,
    ROUND(cancelled, 0)   AS cancelled,
    ROUND(100.0 * cancelled / NULLIF(gross_sales, 0), 1) AS leakage_pct
FROM product_leakage
ORDER BY cancelled DESC
LIMIT 15;


-- ─────────────────────────────────────────────────────────────────────
-- Q5c · Is a country's high leakage driven by one customer?
--       (Checks whether Spain's rate is systemic or a single account.)
-- Skills: subquery in WHERE, RANK() window function
-- ─────────────────────────────────────────────────────────────────────
SELECT
    country, customer_id,
    ROUND(-SUM(line_revenue), 0) AS cancelled,
    RANK() OVER (PARTITION BY country ORDER BY SUM(line_revenue)) AS rank_in_country,
    ROUND(100.0 * SUM(line_revenue) / SUM(SUM(line_revenue)) OVER (PARTITION BY country), 1) AS pct_of_country_cancellations
FROM transactions
WHERE is_cancellation
  AND country IN (
        SELECT country
        FROM transactions
        GROUP BY country
        HAVING SUM(line_revenue) FILTER (WHERE NOT is_cancellation) > 50000
           AND -SUM(line_revenue) FILTER (WHERE is_cancellation)
               > 0.05 * SUM(line_revenue) FILTER (WHERE NOT is_cancellation)
  )
GROUP BY country, customer_id
ORDER BY country, rank_in_country
LIMIT 15;


-- ─────────────────────────────────────────────────────────────────────
-- Q6a · Revenue concentration: what % of customers produce 80% of revenue?
-- Skills: running total with SUM() OVER (ORDER BY …), ROW_NUMBER, window COUNT
-- ─────────────────────────────────────────────────────────────────────
WITH customer_revenue AS (
    SELECT customer_id, SUM(line_revenue) AS revenue
    FROM transactions
    WHERE has_customer
    GROUP BY customer_id
    HAVING SUM(line_revenue) > 0
),
ranked AS (
    SELECT
        customer_id,
        revenue,
        ROW_NUMBER() OVER (ORDER BY revenue DESC)                     AS rn,
        COUNT(*)     OVER ()                                          AS n_customers,
        SUM(revenue) OVER (ORDER BY revenue DESC) / SUM(revenue) OVER () AS cum_share
    FROM customer_revenue
)
SELECT
    MIN(rn)                                          AS customers_needed_for_80pct,
    MAX(n_customers)                                 AS total_customers,
    ROUND(100.0 * MIN(rn) / MAX(n_customers), 1)     AS pct_customers_for_80pct
FROM ranked
WHERE cum_share >= 0.8;


-- ─────────────────────────────────────────────────────────────────────
-- Q6b · How dependent is the business on its top 10 customers?
-- Skills: subquery with LIMIT, scalar subquery for the total
-- ─────────────────────────────────────────────────────────────────────
SELECT
    ROUND(SUM(revenue), 0) AS top10_revenue,
    ROUND(100.0 * SUM(revenue) / (SELECT SUM(line_revenue) FROM transactions WHERE has_customer), 1) AS pct_of_customer_revenue
FROM (
    SELECT customer_id, SUM(line_revenue) AS revenue
    FROM transactions
    WHERE has_customer
    GROUP BY customer_id
    ORDER BY revenue DESC
    LIMIT 10
) top10;


-- ─────────────────────────────────────────────────────────────────────
-- Q7 · Seasonality: do customers acquired in Q4 2010 come back less than
--      customers acquired in Jan–Sep 2010? (months 1–6 after first purchase)
-- Skills: CTEs, CASE bucketing, AVG of a 0/1 flag = a rate
-- ─────────────────────────────────────────────────────────────────────
WITH activity AS (
    SELECT DISTINCT customer_id, DATE_TRUNC('month', invoice_date)::date AS month
    FROM sales WHERE has_customer
),
cohorts AS (
    SELECT customer_id, MIN(month) AS cohort_month FROM activity GROUP BY customer_id
),
cohort_2010 AS (
    SELECT customer_id, cohort_month,
           CASE WHEN EXTRACT(MONTH FROM cohort_month) >= 10 THEN 'Q4 2010' ELSE 'Jan–Sep 2010' END AS acquisition_period
    FROM cohorts
    WHERE EXTRACT(YEAR FROM cohort_month) = 2010
),
returned AS (
    SELECT c.customer_id, c.acquisition_period,
           MAX(CASE WHEN a.month >  c.cohort_month
                     AND a.month <= c.cohort_month + INTERVAL '6 months' THEN 1 ELSE 0 END) AS returned_within_6m
    FROM cohort_2010 c
    JOIN activity a USING (customer_id)
    GROUP BY c.customer_id, c.acquisition_period
)
SELECT
    acquisition_period,
    COUNT(*)                                   AS customers,
    ROUND(100.0 * AVG(returned_within_6m), 1)  AS pct_returned_within_6_months
FROM returned
GROUP BY acquisition_period;

