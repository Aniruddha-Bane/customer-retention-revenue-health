# Retail Customer Retention & Revenue Health

**Which customers drive revenue, which ones are slipping away, and how much is at stake?**
An end-to-end analysis of 1M+ real transactions from a UK online retailer, built for a CRM manager deciding where to spend the retention budget.

**Tools:** Python (pandas, matplotlib) · PostgreSQL · Excel · Power BI

![Cohort retention heatmap](reports/figures/03_cohort_retention.png)

## Business problem
The retailer can see total sales but not how *healthy* that revenue is: how many first-time buyers return, how dependent it is on a few accounts, how much past revenue sits with customers who have gone quiet, and how much is lost to cancellations. Details: [docs/business_problem.md](docs/business_problem.md).

## Key findings
1. **Growth now rests on existing customers.** Jan–Nov 2011 revenue was +2.3% year on year. Returning-customer revenue grew +12%, while new customers fell **37%** (Jul–Nov comparison).
2. **About 1 in 5 new customers buys again** in any given later month (20% month-1 retention).
3. **24% of customers generate 80% of revenue.** The top 10 customers alone generate 16%.
4. **£518k (6.5%) of last-year customer revenue came from 983 customers who have now lapsed.** "Lapsed" means more than 148 days without an order, a threshold taken from the data (90th percentile of purchase gaps), not guessed.
5. **Cancellation leakage is 2.4%.** The countries with the highest rates are driven by single accounts: one customer accounts for 95% of Spain's cancelled value.
6. **Q4 gift-season customers churn faster,** then partly return the next season.

Full evidence: [docs/findings.md](docs/findings.md)

## Recommendations
1. Win back the 50 highest-value lapsed accounts personally (£650k lifetime value).
2. Build a 30/60/90-day second-order journey for new customers.
3. Give Q4 gift buyers a September reactivation journey instead of spring discounts.
4. Alert the account owner when a Champion goes 60 days without an order.
5. Investigate why new-customer acquisition fell.

Details and assumptions: [docs/recommendations.md](docs/recommendations.md)

<table><tr>
<td><img src="reports/figures/06_rfm_segments.png" alt="RFM segments"></td>
<td><img src="reports/figures/02_new_vs_returning.png" alt="New vs returning customers"></td>
</tr><tr>
<td><img src="reports/figures/05_purchase_gaps.png" alt="Purchase gaps"></td>
<td><img src="reports/figures/08_leakage_by_country.png" alt="Leakage by country"></td>
</tr></table>

## Dataset
| | |
|---|---|
| Source | [UCI Machine Learning Repository: Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) |
| Citation | Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D |
| Licence | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| Size | 1,067,371 invoice lines, 1 Dec 2009 – 9 Dec 2011 |

The raw data isn't stored in this repository; see *Reproduce* below. Columns: [docs/data_dictionary.md](docs/data_dictionary.md).

## Approach
| Stage | What was done | Where |
|---|---|---|
| Understand | Profiled types, missing values, invoice types, special codes, and an overlap between the two source sheets | [01_data_exploration](notebooks/01_data_exploration.ipynb) |
| Clean | 8 documented steps with a row-count log and 9 automated validation checks | [src/cleaning/clean.py](src/cleaning/clean.py), [02_data_cleaning](notebooks/02_data_cleaning.ipynb) |
| Analyse (Python) | Monthly KPIs, cohorts, purchase gaps, RFM, revenue at risk, Pareto, leakage | [03_analysis](notebooks/03_analysis.ipynb), [src/analysis/metrics.py](src/analysis/metrics.py) |
| Analyse (SQL) | 14 business queries with CTEs, window functions (`NTILE`, `LAG`, running `SUM`), `FILTER`, `PERCENTILE_CONT`, subqueries | [sql/business_analysis.sql](sql/business_analysis.sql) |
| Excel | 6-sheet workbook driven by formulas (SUMIFS/COUNTIFS/IF/INDEX-MATCH/XLOOKUP), with conditional formatting and an editable lapse threshold | [reports/retention_revenue_workbook.xlsx](reports/retention_revenue_workbook.xlsx) |
| Power BI | Star-schema model, 23 DAX measures, 4 report pages, checked against Python | [reports/dashboard/](reports/dashboard/POWERBI_BUILD_GUIDE.md) |

Data issues worth knowing about:
- **Sheet overlap:** the source spreadsheet's two sheets both contain 1–9 Dec 2010 (22,523 duplicated rows).
- **Mis-keyed orders:** two bulk orders (80,995 units) were entered and cancelled on the same day. They would have inflated leakage from 2.4% to 3.6%.
- **Missing Customer IDs:** 13% of sales have none. These are kept for revenue totals and excluded from customer-level analysis.

Full reasoning: [docs/methodology.md](docs/methodology.md).

## Dashboard (Power BI)
A 4-page Power BI report on a star-schema model. Its numbers were checked against Python: all 222 cohort-retention cells are identical, and the headline measures match except Revenue at Risk. That one is £513.8k in Power BI and £518.0k in Python because the DAX measure also subtracts lapsed customers whose cancellations exceed their purchases. How to open it and how it was verified: [reports/dashboard/](reports/dashboard/POWERBI_BUILD_GUIDE.md).

| Overview | Retention |
|---|---|
| ![Overview page](reports/dashboard/screenshots/1_overview.png) | ![Retention page](reports/dashboard/screenshots/2_retention.png) |
| **Segments** | **Leakage** |
| ![Segments page](reports/dashboard/screenshots/3_segments.png) | ![Leakage page](reports/dashboard/screenshots/4_leakage.png) |

## Limitations
- One retailer, 2009–2011.
- No cost or margin data, so the analysis covers revenue, not profit.
- No marketing data, so it shows patterns but can't establish causes.
- Purchases before Dec 2009 aren't visible, which inflates early "new customer" counts.

## Reproduce
```powershell
git clone https://github.com/Aniruddha-Bane/customer-retention-revenue-health.git
cd customer-retention-revenue-health
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
1. Download `online+retail+ii.zip` from the [UCI page](https://archive.ics.uci.edu/dataset/502/online+retail+ii).
2. Extract `online_retail_II.xlsx` into `data/raw/`.
3. Combine the two sheets into one CSV:
   ```powershell
   python -c "import pandas as pd; s=pd.read_excel('data/raw/online_retail_II.xlsx', sheet_name=None, dtype={'Invoice':str,'StockCode':str}); pd.concat(s.values()).to_csv('data/raw/online_retail_ii_combined.csv', index=False)"
   ```
4. Clean the data:
   ```powershell
   python -m src.cleaning.clean
   ```
5. Run notebooks `01` → `03`. Notebook 03 also writes `reports/tables/`.
6. Optional, for SQL: copy `.env.example` to `.env`, fill in your PostgreSQL details, and run:
   ```powershell
   python -m src.data.load_to_postgres
   ```
   Then run `sql/data_quality.sql` and `sql/business_analysis.sql`.
7. Optional, for Excel and Power BI:
   ```powershell
   python -m src.visualization.build_excel
   ```
   ```powershell
   python -m src.data.build_powerbi_model
   ```
   Then open `reports/dashboard/powerbi/RetentionRevenue.pbip` in Power BI Desktop and click **Refresh**. If your folder differs, set the `DataFolder` parameter (Transform data → Edit parameters) or run `python -m src.visualization.build_powerbi_report` to regenerate the project.

## Project structure
```
data/          raw/ (git-ignored), processed/ (regenerated)
notebooks/     01 exploration · 02 cleaning · 03 analysis
sql/           schema · data_quality · business_analysis
src/           config · cleaning · analysis · data (loaders) · visualization (charts, Excel, Power BI)
reports/       figures · tables · Excel workbook · dashboard (Power BI project + screenshots)
docs/          business problem · methodology · data dictionary · findings · recommendations
```

## Author
**Aniruddha Bane**, aspiring Data Analyst · [GitHub](https://github.com/Aniruddha-Bane)
