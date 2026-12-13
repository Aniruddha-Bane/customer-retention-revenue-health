# Power BI Dashboard

The dashboard is a **Power BI Project** (`.pbip`), generated from code and checked against the Python and SQL results.

```
reports/dashboard/powerbi/
├── RetentionRevenue.pbip                ← open this in Power BI Desktop
├── RetentionRevenue.SemanticModel/      model: tables, relationships, 23 DAX measures (TMDL text files)
└── RetentionRevenue.Report/             4 report pages + theme (PBIR JSON files)
```

Screenshots of every page are in [`screenshots/`](screenshots/).

## Open it
1. Build the model data (once, or after re-cleaning). From the project root:
   ```powershell
   python -m src.data.build_powerbi_model
   ```
   This writes 4 CSVs to `data/processed/powerbi/`.
2. Open `reports/dashboard/powerbi/RetentionRevenue.pbip` in Power BI Desktop (free).
3. Click **Refresh** (Home → Refresh) to load the CSVs.

The project folder points to the data through a parameter called **DataFolder**. If you clone the repo into a different folder, change it in **Transform data → Edit parameters**, or regenerate the project (next section) so it picks up your path.

## Regenerate it
```powershell
python -m src.visualization.build_powerbi_report
```
[`src/visualization/build_powerbi_report.py`](../../src/visualization/build_powerbi_report.py) writes the whole project: Power Query loads, column types, relationships, measures, theme, and every visual's position and formatting. It leaves Power BI's local `.pbi` cache alone. Close Power BI Desktop before regenerating.

## Model (star schema)
| Table | Rows | Role |
|---|---|---|
| fact_sales | 1,021,268 | one row per invoice line (cancellations included as negative lines) |
| dim_customer | 5,876 | RFM scores, segment, lapse flag, cohort month (plus one `GUEST` row) |
| dim_product | 4,738 | stock code → most common description |
| dim_date | 739 | continuous calendar, marked as the date table |

Relationships are many-to-one and single-direction: `fact_sales` → `dim_customer` (customer_key), → `dim_product` (stock_code), → `dim_date` (date).

Two details came out of testing in Power BI:
- **Trailing spaces in keys.** Power BI ignores trailing spaces when it matches text keys, so stock code `"47503J "` collided with `"47503J"`. Stock codes are trimmed when the model data is built.
- **Cohort for every buyer.** `cohort_month` is set for every customer who ever bought, including the few with net-negative revenue. Without that, the retention matrix counted 2 fewer customers in the Dec 2009 cohort than Python did.

## Measures
All measures live in the `_Measures` table ([TMDL source](powerbi/RetentionRevenue.SemanticModel/definition/tables/_Measures.tmdl)). The main ones:

| Measure | Definition |
|---|---|
| Gross Sales | sum of `line_revenue` on non-cancelled lines |
| Cancelled | minus the sum on cancelled lines |
| Net Revenue | Gross Sales − Cancelled |
| Leakage Rate | Cancelled ÷ Gross Sales |
| Orders, AOV | distinct non-cancelled invoices; Gross Sales ÷ Orders |
| Active / New / Returning Customers | distinct identified buyers; new = first purchase in the period |
| Customers (RFM), Lapsed Customers | customers in the RFM base; those silent for more than 148 days |
| Share of Customer Revenue | a segment's net revenue ÷ net revenue of all RFM customers (blank for guests and net-negative customers) |
| Revenue at Risk | last-12-months net revenue from customers who are now lapsed |
| Cohort Size, Retention % | customers in a first-purchase month; share of them buying again N months later (months 1–12) |

`KEEPFILTERS` keeps the RFM measures correct whatever the visual groups by, so guest and net-negative rows come out blank instead of borrowing totals.

## Pages
| Page | What it shows |
|---|---|
| Overview | KPI cards, monthly net revenue, returning vs new customers, year and country slicers |
| Retention | cohort matrix (cohort month × months 1–12) with a colour scale, and key findings |
| Segments | RFM customers, lapsed customers, revenue at risk, segment bar charts and summary table |
| Leakage | gross sales, cancelled value, leakage rate by country (≥ £50k gross sales) and by product |

Large £ values use Power BI's display units on cards (£18.9M) and a £K suffix in tables, so they read the same whatever the Windows number format.

## Verification
Checked by querying the model in Power BI Desktop with DAX (no slicers applied):

| Check | Power BI | Python / SQL |
|---|---|---|
| Gross Sales | £19,398,208 | £19,398,208 |
| Cancelled | £470,809 | £470,809 |
| Net Revenue | £18,927,399 | £18,927,399 |
| Leakage Rate | 2.4% | 2.4% |
| Orders | 39,514 | 39,514 |
| AOV | £490.92 | £490.92 |
| Active Customers | 5,852 | 5,852 |
| Customers (RFM) · Lapsed | 5,832 · 2,570 | 5,832 · 2,570 |
| Champions share of customer revenue | 70.0% (Loyal 10.1%, At Risk 8.8%) | same |
| Retention matrix | 222 cells | identical to `reports/tables/cohort_retention.csv` in all 222 cells |
| Revenue at Risk | £513,835 | £518,035 in the findings |

The Revenue at Risk difference is a definition choice, not an error: Python counts only lapsed customers whose 12-month net revenue is positive, while the DAX measure nets all lapsed customers (a few have more cancellations than purchases).

## Note on how this was built
The project files were generated by a Python script rather than built by clicking through Power BI Desktop. Before presenting the dashboard, rebuild one page by hand (load the CSVs, create the relationships, write `Net Revenue`, `Retention %` and `Share of Customer Revenue`, and build the cohort matrix) so you can explain every step in an interview.
