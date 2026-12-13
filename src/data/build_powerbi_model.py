"""
Build a star-schema extract for Power BI.

    python -m src.data.build_powerbi_model

Output (data/processed/powerbi/, git-ignored, regenerate any time):
    fact_sales.csv     one row per invoice line (sales + cancellations)
    dim_customer.csv   one row per customer + a 'GUEST' row for lines without an ID
    dim_product.csv    one row per stock code
    dim_date.csv       one row per calendar day of the data period

Why a star schema: Power BI filters flow from small dimension tables to one
fact table. That keeps DAX simple and slicers fast, and it is how analysts model
data in industry (Kimball). Power BI could also load the flat file, but then
every slicer scans 1M rows of repeated text.
"""
import pandas as pd

from src.analysis import metrics as m
from src.config import settings as cfg

OUT = cfg.DATA_PROCESSED / "powerbi"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    df = m.load_clean()
    # Power BI ignores trailing spaces when matching text keys, so "47503J " and "47503J" would
    # collide in dim_product (same product). Trim stock codes so every key is unique there too.
    df["stock_code"] = df["stock_code"].str.strip()

    # ── dim_customer: RFM + cohort attributes per customer ──
    rfm = m.rfm(df, cfg.LAPSE_DAYS)
    cohort = df[~df.is_cancellation & df.has_customer].groupby("customer_id")["month"].min().astype(str)
    dim_c = rfm[["country", "recency_days", "frequency", "monetary", "R", "F", "M", "segment", "is_lapsed"]].copy()
    dim_c = dim_c.join(cohort.rename("cohort_month"))
    # Customers excluded from RFM (net revenue <= 0) still need a row so the fact table joins
    missing = sorted(set(df.loc[df.has_customer, "customer_id"]) - set(dim_c.index))
    extra = pd.DataFrame(index=pd.Index(missing, name="customer_id"))
    extra["segment"] = "Net negative (excluded)"
    dim_c = pd.concat([dim_c, extra])
    # Cohort applies to every customer who ever bought (matches metrics.cohort_retention), not just the RFM base
    dim_c["cohort_month"] = cohort.reindex(dim_c.index)
    dim_c.loc["GUEST", ["segment", "country"]] = ["Guest (no Customer ID)", "Unknown"]
    dim_c.index.name = "customer_key"
    dim_c["segment_order"] = dim_c["segment"].map({s: i for i, s in enumerate(m.SEGMENT_ORDER, start=1)}).fillna(99).astype(int)
    # Nullable integers, so the CSV says "1" not "1.0" (Power BI whole-number columns reject "1.0")
    for col in ["recency_days", "frequency", "R", "F", "M"]:
        dim_c[col] = dim_c[col].astype("Int64")
    dim_c.reset_index().to_csv(OUT / "dim_customer.csv", index=False)

    # ── dim_product: most common description per code ──
    dim_p = (df.groupby("stock_code")["description"]
               .agg(lambda s: s.mode().iat[0] if s.notna().any() else "Unknown")
               .rename("product_name").reset_index())
    dim_p.to_csv(OUT / "dim_product.csv", index=False)

    # ── dim_date: continuous calendar (required for DAX time intelligence) ──
    days = pd.date_range(df.invoice_date.min().normalize(), df.invoice_date.max().normalize(), freq="D")
    dim_d = pd.DataFrame({"date": days})
    dim_d["year"] = dim_d.date.dt.year
    dim_d["quarter"] = "Q" + dim_d.date.dt.quarter.astype(str)
    dim_d["month_num"] = dim_d.date.dt.month
    dim_d["month_name"] = dim_d.date.dt.strftime("%b")
    dim_d["year_month"] = dim_d.date.dt.strftime("%Y-%m")
    dim_d["weekday"] = dim_d.date.dt.strftime("%a")
    dim_d["weekday_num"] = dim_d.date.dt.day_of_week + 1
    dim_d["is_partial_month"] = dim_d["year_month"] == cfg.PARTIAL_MONTH
    dim_d.to_csv(OUT / "dim_date.csv", index=False, date_format="%Y-%m-%d")

    # ── fact_sales ──
    fact = df[["invoice", "stock_code", "customer_id", "country", "invoice_date", "quantity",
               "unit_price", "line_revenue", "is_cancellation"]].copy()
    fact["customer_key"] = fact.pop("customer_id").fillna("GUEST")
    fact["date"] = fact["invoice_date"].dt.date
    # Months since the customer's first purchase month (0 = first month): drives the cohort retention matrix
    first = df[~df.is_cancellation & df.has_customer].groupby("customer_id")["month"].min()
    month_index = df["month"].dt.year * 12 + df["month"].dt.month
    first_index = df["customer_id"].map(first.dt.year * 12 + first.dt.month)
    fact["months_since_first"] = (month_index - first_index).astype("Int64")
    fact.to_csv(OUT / "fact_sales.csv", index=False)

    for f in sorted(OUT.glob("*.csv")):
        print(f"{f.name:20s} {sum(1 for _ in open(f, encoding='utf-8')) - 1:>10,} rows  {f.stat().st_size/1e6:6.1f} MB")


if __name__ == "__main__":
    main()
