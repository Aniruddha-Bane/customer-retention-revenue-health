# Data Dictionary

## Source (Stage 4)
| Item | Detail |
|---|---|
| Dataset | Online Retail II |
| Publisher | UCI Machine Learning Repository, dataset id 502: https://archive.ics.uci.edu/dataset/502/online+retail+ii |
| Creator / citation | Chen, D. (2012). *Online Retail II* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D |
| Licence | CC BY 4.0. Any use is allowed with attribution |
| Downloaded | 2026-12-09 from `https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip` |
| File | `online_retail_ii.zip` (43.5 MB) → `online_retail_II.xlsx`, 2 sheets |
| SHA-256 (zip) | `572E36277C2390FBFDE10664750731E0A86F55E33470D91919085F0408E67BFB` |
| Rows | Sheet "Year 2009-2010": 525,461 · Sheet "Year 2010-2011": 541,910 · **Combined: 1,067,371** (matches UCI) |
| Period | 2009-12-01 07:45 → 2011-12-09 12:50 |
| Local copies | `data/raw/` (git-ignored). `online_retail_ii_combined.csv` is a format conversion only: both sheets stacked, no cleaning |

## Raw columns
Descriptions come from the UCI documentation. Observed types and quirks get filled in during Stage 5.

| Column | Meaning (UCI) | Expected type | Observed in Stage 5 |
|---|---|---|---|
| Invoice | Invoice number, 6 digits, unique per transaction. Starts with **"C"** = cancellation | text | |
| StockCode | Product code, 5 digits, unique per product (some special codes, e.g. POST) | text | |
| Description | Product name | text | |
| Quantity | Units of the product in this invoice line | integer | |
| InvoiceDate | Date and time the transaction was generated | datetime | |
| Price | Unit price in pounds sterling (£) | decimal | |
| Customer ID | Customer number, 5 digits, unique per customer | text/integer | |
| Country | Country where the customer lives | text | |

## First observations at download (to investigate in Stage 5)
- **Sheet overlap:** sheet 1 ends 2010-12-09 and sheet 2 starts 2010-12-01. 22,523 sheet-2 rows fall in that window, so 1–9 Dec 2010 may appear twice.
- **34,335 fully identical rows** in the combined data. Some come from the sheet overlap and some may be genuine duplicate lines. We need to separate the two before deciding what to drop.
