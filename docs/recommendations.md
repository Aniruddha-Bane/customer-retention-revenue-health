# Recommendations (Stage 12)

Ordered by expected value and ease. Impact estimates are **illustrative**: each states its assumption, and none is a forecast. The data has no cost or margin information, so all figures are revenue, not profit.

| # | Recommendation | Based on | Effort |
|---|---|---|---|
| 1 | **Win back the top 50 lapsed accounts** with a personal call or email from an account manager | Insight 5 | Low |
| 2 | **Build a 30/60/90-day "second order" journey** for every new customer | Insights 2, 1 | Medium |
| 3 | **Give Q4 gift-season customers their own journey**, reactivated each September | Insights 3, 7 | Low |
| 4 | **Protect Champions** with a named account owner and an alert when one goes 60 days without ordering | Insight 4 | Low |
| 5 | **Investigate acquisition:** find out why new customers fell 37% | Insight 1 | Medium |
| 6 | **Fix cancellations account by account**, not by country | Insight 6 | Low |
| 7 | **Capture a Customer ID on every order** | Data quality | Medium |

## Details

**1. Win back the top 50 lapsed accounts.**
The 50 highest-value lapsed customers hold £650k of lifetime revenue. Export the list from SQL Q4c or the Excel Customer_Lookup sheet and assign each to a person.
*Illustration:* if 20% of them return at their past average yearly spend, that recovers roughly £60–65k a year. (Assumption: half their lifetime revenue was spent per year over the 2-year window. This is a test hypothesis, not a promise.) Measure it by comparing reactivation against a held-out group of similar lapsed accounts that weren't contacted.

**2. Build a 30/60/90-day "second order" journey.**
Month-1 retention is only ~20%. Send a reorder reminder, best-sellers in the customer's category, and a small incentive tied to a second order within 60 days.
*Measure:* the month-1 to month-3 retention of new cohorts, against the ~20% baseline.

**3. Give Q4 gift-season customers their own journey.**
Q4 customers drop to ~10% monthly retention but return near the next Christmas. Instead of spring discounts, send a September reactivation, timed ahead of the Sep–Nov peak that brings in 41% of sales.

**4. Protect Champions.**
A quarter of customers bring in 70% of revenue, and losing one Champion costs as much as many small accounts. Alert the account owner when a Champion goes 60 days without an order, which is about twice the median 32-day gap.

**5. Investigate acquisition.**
Returning customers are carrying growth, and the acquisition funnel is shrinking. This data can't say why: it has no marketing or channel information. The next step is to pull marketing spend and channel data for 2010–2011.

**6. Fix cancellations account by account.**
95% of Spain's cancelled value is one customer. Review the top 20 cancelling accounts (38% of cancelled value) for order-accuracy or stock problems.

**7. Capture a Customer ID on every order.**
13% of sales have no Customer ID, so they're invisible to retention analysis. Requiring an account or email at checkout would close this gap.

## What this analysis cannot say
- **Profit impact:** there's no cost or margin data.
- **Why customers lapse:** there's no satisfaction, delivery or marketing data.
- **Whether any recommendation works:** each one needs a controlled test (a holdout group) before rollout.
