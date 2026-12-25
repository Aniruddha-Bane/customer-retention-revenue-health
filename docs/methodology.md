# Methodology

## Pipeline
```
UCI xlsx (2 sheets) ─► combined CSV ─► src/cleaning/clean.py ─► transactions_clean.csv
                                                        │
          ┌──────────────────────┬──────────────────────┼─────────────────────────┐
          ▼                      ▼                      ▼                         ▼
 notebooks/03 (Python)   PostgreSQL (sql/*.sql)   Excel workbook        Power BI project (.pbip)
 metrics + charts        same questions in SQL    (formulas)            star schema + DAX, 4 pages
```
Python and SQL answer the same questions independently, and their totals are reconciled (`sql/data_quality.sql` DQ3). The Power BI model was checked the same way: all 222 cohort-retention cells match Python, and so do the headline measures except Revenue at Risk, which uses a slightly different definition (details in `reports/dashboard/POWERBI_BUILD_GUIDE.md`).

## Cleaning decisions (Stage 6)
| # | Step | Rows | Why | Alternative considered |
|---|---|---|---|---|
| 1 | Remove sheet-overlap copies | 22,523 | Sheet 2 repeats 1–9 Dec 2010; every row is an exact copy of sheet 1 (verified by merge) | Keep both: would double-count 9 days |
| 2 | Remove exact duplicate lines | 11,812 | Identical invoice, product, quantity, price, timestamp and customer. Assumed to be entry duplicates | Keep: would add £57k (0.3% of gross) of possibly double-entered sales |
| 3 | Remove 'A' invoices | 6 | "Adjust bad debt" accounting entries, not sales | n/a |
| 4 | Separate non-product codes | 5,795 | Postage, carriage, fees, manual adjustments, discounts, vouchers, tests. Saved to `non_product_lines.csv` | Include: would mix shipping and fees into product revenue |
| 5 | Remove stock write-offs | 3,391 | Quantity ≤ 0 on non-cancellation invoices; all have price 0 and no customer | n/a |
| 6 | Remove price ≤ 0 | 2,572 | Free or sample lines with no revenue meaning | n/a |
| 7 | Remove mis-keyed bulk orders | 4 | ≥ 10,000 units entered and fully cancelled for the same customer and product (e.g. 80,995 units on 9 Dec 2011) | Keep: would inflate gross sales and leakage by ~£250k |
| 8 | Customer ID float → text | all | `NaN` forced the column to float (13085.0) | n/a |
| – | **Missing Customer ID kept** | 227,089 lines | Real sales: counted in revenue, excluded from customer-level analysis | Drop: would understate revenue by 13% |

Result: 1,067,371 raw lines → **1,021,268** clean product lines. The full log is in `data/processed/cleaning_log.csv`, and the validation checks are in notebook 02.

## Metric definitions
| Metric | Definition |
|---|---|
| Gross sales | Σ line_revenue on non-cancellation lines |
| Net revenue | Gross sales + cancellation lines (negative) |
| Leakage rate | −Σ cancellations ÷ gross sales |
| Order | Distinct non-cancellation invoice |
| AOV | Gross sales ÷ orders |
| New customer (month) | Customer whose first purchase falls in that month |
| Cohort | Month of first purchase. Retention at month *k* = share of the cohort with a purchase in cohort + *k* |
| Snapshot date | 2011-12-10 (day after the last invoice) |
| Recency | Calendar days from the last purchase date to the snapshot |
| Frequency | Distinct purchase invoices |
| Monetary | Net revenue (after cancellations). Customers with ≤ 0 are excluded from RFM (41) |
| R/F/M scores | Quintiles (1–5) using `rank(method="first")` + `qcut`. SQL uses `NTILE(5)`; ties may differ at the edges |
| Segments | Champions R≥4 & F≥4 · Loyal R≥3 & F≥4 · Potential Loyalists R≥4 & F 2–3 · New R≥4 & F=1 · At Risk R≤2 & F≥3 · Hibernating/Lost R≤2 & F≤2 · Need Attention = the rest |
| Lapsed | Recency > **148 days** = 90th percentile of gaps between consecutive purchase days (27,024 gaps) |
| Revenue at risk | Last-12-month net revenue (10 Dec 2010 – 9 Dec 2011) of now-lapsed customers with positive 12-month revenue |

## A check that mattered: 984 or 983 lapsed customers?
Without rounding, `revenue_at_risk()` in Python counts **984** lapsed customers with revenue in the last 12 months. SQL counts **983**.

The extra one is customer 13762. Their only order in that period (£306.72, 5 May 2011) was cancelled in full two weeks later. Python adds the lines as floating-point numbers, which leaves 0.0000000000000036 instead of 0, so the customer still counted as having revenue. PostgreSQL stores `line_revenue` as `NUMERIC`, so the same sum is exactly 0.

The fix is `at_risk.round(2) > 0` in `src/analysis/metrics.py`. The £518,035 total is the same either way.

## Assumptions and limitations
- **Single retailer, 2009–2011.** The patterns illustrate the method; they aren't current UK benchmarks.
- **Left-censoring:** purchases before Dec 2009 can't be seen. This inflates early "new customer" counts and makes the Dec-2009 cohort atypical.
- **Right-censoring:** recent cohorts haven't had time to show long-term retention. Dec 2011 is a partial month.
- **Cancellations** may refer to purchases made before the data starts.
- **No cost, margin, marketing or channel data,** so no profit figures and no causal claims.
- **Many customers are wholesalers,** so B2C retention benchmarks don't apply directly.
- **Exact-duplicate removal (step 2)** is an assumption. It changes gross sales by £57k (0.3%).

## Tools
Python 3.14 (pandas 3, matplotlib) · PostgreSQL 17 · Excel 2021 · Power BI Desktop (project generated by `src/visualization/build_powerbi_report.py`). Chart and dashboard colours were checked with a colour-blind-safety validator.

