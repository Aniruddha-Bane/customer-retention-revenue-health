# Findings (Stage 11)

Audience: Head of E-commerce / CRM Manager. All numbers come from `notebooks/03_analysis.ipynb` and are reproduced in `sql/business_analysis.sql`.
Period: 1 Dec 2009 – 9 Dec 2011, on cleaned product lines (see `methodology.md`).

## Headline
| KPI | Value |
|---|---|
| Gross sales | £19.40M |
| Cancelled | £0.47M (**2.4%** leakage) |
| Net revenue | £18.93M |
| Orders / AOV | 39,514 orders · £491 average order |
| Customers (with ID) | 5,852 · 72.5% have ordered more than once |
| Sales with no Customer ID | 13.1% of gross sales (can't be used for retention analysis) |

---

### Insight 1: Growth now depends almost entirely on existing customers; new-customer acquisition has fallen sharply
- **What happened:** Jan–Nov 2011 net revenue was +2.3% vs Jan–Nov 2010. Revenue from **returning** customers grew **+12.1%** (£6.14M → £6.88M), while revenue from customers in their **first month** fell **−53.8%** (£1.51M → £0.70M).
- **What it indicates:** new customers per month fell from 1,288 (Jul–Nov 2010) to 808 (Jul–Nov 2011), **−37%**.
- **Why it matters:** flat headline growth hides a shrinking acquisition funnel. Once existing customers lapse, there are fewer new ones to replace them.
- **Evidence:** `02_new_vs_returning.png`; Q1b/Q1c in SQL.
- **Caveat:** the data starts in Dec 2009, so some "new" customers in early 2010 had probably bought before (left-censoring). That inflates 2010's new counts, which is why the Jul–Nov comparison is the fairer one.

### Insight 2: Only about 1 in 5 new customers buy again in any given later month
- **What happened:** average cohort retention is **20.4% in month 1**, 20.7% in month 3 and 16.8% in month 6 (excluding the Dec-2009 cohort, which mixes in pre-existing customers).
- **What it indicates:** most new customers don't form a habit. Even so, 72.5% of customers order more than once *at some point* (wholesale buyers restock irregularly).
- **Why it matters:** the first 1–3 months after a first order are the main window for turning a new customer into a repeat one.
- **Evidence:** `03_cohort_retention.png`; Q2 in SQL.

### Insight 3: Customers acquired in Q4 (gift season) drop off faster, then partly come back the next Christmas
- **What happened:** for 2010 cohorts, Q4-acquired customers return at **~8–11%** per month in months 2–9, against **~15–24%** for Jan–Sep cohorts. At month 11–12 they rise back to ~16%.
- **What it indicates:** many Q4 customers are seasonal gift buyers, not regular stockists.
- **Why it matters:** treating Q4 acquisitions like normal customers wastes retention spend in spring. They need a "see you next season" journey timed for September.
- **Evidence:** `04_q4_vs_other_retention.png`; Q7 in SQL.

### Insight 4: Revenue is highly concentrated, with 24% of customers producing 80% of revenue
- **What happened:** **Champions** (25% of customers) generate **70%** of customer revenue. The top **10 customers alone produce 16%**.
- **What it indicates:** a classic Pareto structure, typical of B2B and wholesale.
- **Why it matters:** losing even a few top accounts would hurt more than losing hundreds of small ones. None of the 1,456 Champions is currently lapsed, which is good news.
- **Evidence:** `06_rfm_segments.png`, `07_pareto.png`; Q3, Q6a, Q6b in SQL.

### Insight 5: £518k of last-year revenue came from customers who have now gone silent
- **What happened:** "lapsed" is defined from the data. **90% of repeat purchases happen within 148 days**, so a customer silent for more than 148 days is unusual. **983 customers** who bought in the last 12 months are now lapsed, and they produced **£518,035 (6.5%)** of last-12-month customer revenue.
- **What it indicates:** the **At Risk** segment (825 customers, avg 5 orders, **£1.44M lifetime revenue**, median 374 days since last order) is the most valuable lapsed group. The **top 50 lapsed customers hold £650k** of lifetime revenue (27% of all lapsed value).
- **Why it matters:** this is a short, named list the CRM team can act on immediately.
- **Sensitivity:** at a 90-day threshold the at-risk figure is £837k (10.5%); at 180 days it's £395k (5.0%). The conclusion (a sizeable, concentrated at-risk group) holds at every threshold tested.
- **Evidence:** `05_purchase_gaps.png`; Q4a/Q4b/Q4c in SQL; Customer_Lookup sheet in Excel.

### Insight 6: Cancellation leakage is low overall (2.4%), and the "high-leakage countries" are really single accounts
- **What happened:** Spain (13.3%), Denmark (6.0%) and France (5.7%) have the highest cancellation rates among countries with more than £50k in sales. But **95% of Spain's cancelled value comes from one customer**, and 73% of France's from one customer.
- **What it indicates:** leakage is an **account-level** issue, not a regional one. The top 20 customers account for 38% of all cancelled value.
- **Why it matters:** a country-wide policy change would be the wrong fix. A conversation with a handful of accounts is the right one.
- **Evidence:** `08_leakage_by_country.png`; Q5a–Q5c in SQL.
- **Data note:** two mis-keyed bulk orders (80,995 and 74,215 units, entered and cancelled the same day) were removed in cleaning. Left in, they would have inflated "leakage" from 2.4% to 3.6%.

### Insight 7: Revenue is strongly seasonal
- **What happened:** Sep–Nov produced **41%** of Jan–Nov 2011 sales. November is the peak month in both years (£1.43M net in Nov 2011).
- **Why it matters:** retention and reactivation campaigns should land **in August–September**, before the peak, not during it.
- **Evidence:** `01_monthly_net_revenue.png`.
