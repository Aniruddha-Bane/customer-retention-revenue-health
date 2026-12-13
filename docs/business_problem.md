# Business Problem — Retail Customer Retention & Revenue Health

> Lifecycle Stages 1–3 (Idea → Problem definition → Research).
> Status: **draft v1 (2026-12-09)**. Items marked 🔎 get confirmed or adjusted after Stage 5 (data understanding). We never fix a threshold before we've looked at the data.

## 1. Business context
The company is a UK-based, online-only retailer selling giftware and home décor. Many of its customers are **wholesalers**, small shops that buy in bulk to resell. The data covers every transaction between **1 Dec 2009 and 9 Dec 2011**.

Online retailers like this one depend on **repeat customers**. Winning a new customer (through ads, discounts or marketplace fees) usually costs more than getting an existing one to buy again. That makes these questions central for a CRM team:
- Do new customers come back?
- Who drives the revenue?
- Who is slipping away?

## 2. Stakeholder
**Primary:** Head of E-commerce / CRM Manager. They decide where to spend the retention budget (email campaigns, loyalty offers, account management for key wholesale buyers).
**Secondary:** Finance (revenue quality and losses from cancellations), Merchandising (products that are often cancelled or returned).

## 3. Problem statement
The retailer can see its total sales, but it **can't tell how healthy that revenue is**:
- how much depends on a small group of customers
- how many first-time buyers ever return
- how much past revenue belongs to customers who have stopped buying
- how much is lost to cancellations and returns

Without this, the retention budget gets spread evenly instead of aimed where it protects the most revenue.

## 4. Business objective
Give the CRM team an evidence-based view of **customer retention and revenue quality**, so they can:
1. Prioritise which customer segments to retain, reactivate or simply maintain.
2. Size the **revenue at risk** from lapsing customers.
3. Find the main drivers of **revenue leakage** (cancellations and returns).

## 5. Analytical questions
| # | Question | Main method |
|---|---|---|
| Q1 | How are net revenue, orders and active customers trending month by month? Is growth coming from **new or returning** customers? | SQL GROUP BY + date functions; Python trend charts |
| Q2 | **Cohort retention:** of the customers whose first purchase was in month X, what % bought again 1, 2, 3 … months later? | SQL CTE + window functions (`MIN() OVER`); Python heatmap |
| Q3 | **RFM segmentation:** how do customers split into segments (e.g. Champions, Loyal, At-Risk, Lost), and what share of revenue does each hold? | SQL `NTILE()`; Python; Power BI |
| Q4 | **Revenue at risk:** how much revenue in the last 12 months came from customers who are now **lapsed** (no purchase in more than N days)? 🔎 N is set from the actual time between repeat purchases. | SQL CASE + date arithmetic |
| Q5 | **Revenue leakage:** what % of gross sales is cancelled or returned? Which products, countries and customer types drive it? | SQL CASE + aggregation; Excel pivot |
| Q6 | **Concentration:** what % of customers produce 80% of revenue? How dependent is the business on its top 10 customers? | SQL window running total; Pareto chart |
| Q7 | **Seasonality:** how strong is the Q4 (gift season) peak, and does retention differ for customers acquired in Q4? | Python; Power BI |

## 6. KPIs (exact definitions get locked in `methodology.md` after cleaning)
| KPI | Draft definition |
|---|---|
| Net revenue | Σ(Quantity × Price) over valid product lines, after removing cancellations 🔎 |
| Gross sales | Σ(Quantity × Price) over valid product lines *before* cancellations and returns |
| Leakage rate | (Gross sales − Net revenue) ÷ Gross sales |
| Orders | Count of distinct non-cancelled invoices |
| AOV | Net revenue ÷ Orders |
| Active customers (month) | Distinct customers with ≥1 non-cancelled invoice that month |
| Repeat-purchase rate | Customers with ≥2 invoices ÷ all customers |
| Cohort retention (month k) | Customers of cohort *c* active in month *c+k* ÷ cohort size |
| Lapsed customer | Last purchase more than N days before the dataset's end date 🔎 |
| Revenue at risk | Last-12-month net revenue from customers who are now lapsed |

## 7. Expected outcome
- A cleaned, documented dataset loaded into PostgreSQL.
- About 15–20 SQL queries, each answering a stated business question.
- Python notebooks covering EDA, the cohort heatmap, RFM and the Pareto chart.
- An Excel workbook (leakage pivots and an RFM lookup), built only where it adds value.
- A Power BI dashboard with Overview, Retention, Segments and Leakage pages.
- A findings and recommendations write-up for the CRM manager.

## 8. Research notes (Stage 3)
**Dataset**
- **Source:** UCI Machine Learning Repository, *Online Retail II*, id 502. Creator: Daqing Chen. DOI: 10.24432/C5CG6D.
- **Licence:** CC BY 4.0. Any use is allowed if the creator is credited (credit goes in the README).
- **Size:** 1,067,371 rows; one xlsx with two sheets (2009–2010 and 2010–2011).
- **Columns:** Invoice, StockCode, Description, Quantity, InvoiceDate, Price, Customer ID, Country.

**Known data challenges (to confirm in Stage 5)**
- Cancelled invoices start with **"C"** and have negative quantities.
- Some rows have **no Customer ID**. They count toward revenue totals but can't be used in customer-level analysis. This is an important decision to document.
- Non-product stock codes such as postage (POST), manual adjustments (M), bank charges and Amazon fees.
- Zero or negative prices, plus duplicate rows.
- The final month (Dec 2011) only runs to the 9th, so it's a **partial month** that has to be flagged in trend charts.

**Originality: how this differs from typical public notebooks.** Most public work on this dataset stops at RFM clustering or a basic cohort chart. This project adds:
1. A **behaviour-based definition of a lapsed customer**, justified from the data.
2. **Revenue at risk** in money terms, which is what a CRM manager actually budgets against.
3. **Revenue leakage**, which ties cancellations to products and customers.
4. A recommendation for **each segment**, with its assumptions stated.

**Limitations known up front**
- The data covers one retailer and ends in 2011. Findings show *method and patterns*, not current UK retail benchmarks.
- There's no cost or margin data, so we can analyse revenue but not profit.
- There's no marketing or channel data, so we can't measure what caused customers to return.
- Many customers are wholesalers, so B2C retention benchmarks don't apply directly.
