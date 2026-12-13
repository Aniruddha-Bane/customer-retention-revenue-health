"""
Business metrics for the retention & revenue-health analysis.
Each function answers one analytical question from docs/business_problem.md.

Conventions
- Net revenue    = sales lines + cancellation lines (cancellations are negative)
- Gross sales    = sales lines only (before cancellations)
- Customer-level analysis uses only lines WITH a customer_id
- Snapshot date  = day after the last invoice (2011-12-10), the "today" of the data
"""
import pandas as pd

from src.config import settings as cfg


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(
        cfg.DATA_PROCESSED / "transactions_clean.csv",
        dtype={"invoice": str, "stock_code": str, "customer_id": str},
        parse_dates=["invoice_date"],
    )
    df["month"] = df["invoice_date"].dt.to_period("M")
    return df


def snapshot_date(df) -> pd.Timestamp:
    return df["invoice_date"].max().normalize() + pd.Timedelta(days=1)


# Q1 ─ Monthly KPIs and new vs returning customers
def monthly_kpis(df) -> pd.DataFrame:
    sales = df[~df.is_cancellation]
    out = pd.DataFrame({
        "gross_sales": sales.groupby("month")["line_revenue"].sum(),
        "cancellations": df[df.is_cancellation].groupby("month")["line_revenue"].sum(),
        "orders": sales.groupby("month")["invoice"].nunique(),
        "active_customers": sales[sales.has_customer].groupby("month")["customer_id"].nunique(),
    }).fillna(0)
    out["net_revenue"] = out["gross_sales"] + out["cancellations"]
    out["aov"] = out["gross_sales"] / out["orders"]

    # A customer is "new" in the month of their first purchase
    cust = sales[sales.has_customer]
    first_month = cust.groupby("customer_id")["month"].min().rename("first_month")
    cm = cust[["customer_id", "month"]].drop_duplicates().join(first_month, on="customer_id")
    cm["type"] = (cm["month"] == cm["first_month"]).map({True: "new", False: "returning"})
    nr = cm.groupby(["month", "type"]).size().unstack(fill_value=0)
    out = out.join(nr.rename(columns={"new": "new_customers", "returning": "returning_customers"}))

    # Net revenue from new vs returning customers
    rev = cust.join(first_month, on="customer_id")
    rev["type"] = (rev["month"] == rev["first_month"]).map({True: "new", False: "returning"})
    rev_nr = rev.groupby(["month", "type"])["line_revenue"].sum().unstack(fill_value=0)
    out["revenue_new"] = rev_nr.get("new", 0)
    out["revenue_returning"] = rev_nr.get("returning", 0)
    out["is_partial_month"] = out.index.astype(str) == cfg.PARTIAL_MONTH
    return out


# Q2 ─ Cohort retention
def cohort_retention(df) -> pd.DataFrame:
    """Rows = acquisition month, columns = months since first purchase, values = % retained."""
    cust = df[~df.is_cancellation & df.has_customer][["customer_id", "month"]].drop_duplicates()
    cust["cohort"] = cust.groupby("customer_id")["month"].transform("min")
    cust["age"] = (cust["month"] - cust["cohort"]).apply(lambda x: x.n)
    counts = cust.pivot_table(index="cohort", columns="age", values="customer_id", aggfunc="nunique")
    return counts.div(counts[0], axis=0)


def cohort_sizes(df) -> pd.Series:
    cust = df[~df.is_cancellation & df.has_customer]
    return cust.groupby("customer_id")["month"].min().value_counts().sort_index()


# Q4 helper ─ how long do customers normally wait between purchases?
def inter_purchase_gaps(df) -> pd.Series:
    """Days between consecutive purchase DAYS of the same customer."""
    days = (df[~df.is_cancellation & df.has_customer]
            .assign(day=lambda d: d.invoice_date.dt.normalize())
            [["customer_id", "day"]].drop_duplicates()
            .sort_values(["customer_id", "day"]))
    return days.groupby("customer_id")["day"].diff().dt.days.dropna()


# Q3 ─ RFM segmentation
SEGMENT_ORDER = ["Champions", "Loyal", "Potential Loyalists", "New Customers",
                 "Need Attention", "At Risk", "Hibernating / Lost"]


def _segment(r, f):
    if r >= 4 and f >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal"
    if r >= 4 and f >= 2:
        return "Potential Loyalists"
    if r >= 4 and f == 1:
        return "New Customers"
    if r <= 2 and f >= 3:
        return "At Risk"
    if r <= 2:
        return "Hibernating / Lost"
    return "Need Attention"


def rfm(df, lapse_days: int) -> pd.DataFrame:
    snap = snapshot_date(df)
    cust = df[df.has_customer]
    sales = cust[~cust.is_cancellation]
    t = pd.DataFrame({
        "last_purchase": sales.groupby("customer_id")["invoice_date"].max(),
        "first_purchase": sales.groupby("customer_id")["invoice_date"].min(),
        "frequency": sales.groupby("customer_id")["invoice"].nunique(),
        "monetary": cust.groupby("customer_id")["line_revenue"].sum(),   # net of cancellations
        "country": sales.groupby("customer_id")["country"].agg(lambda s: s.mode().iat[0]),
    }).dropna(subset=["last_purchase"])
    # Calendar days since the last purchase DATE (matches SQL: DATE '2011-12-10' - last_date::date)
    t["recency_days"] = (snap - t["last_purchase"].dt.normalize()).dt.days
    # Customers whose cancellations equal or exceed purchases are excluded.
    # round(2): a fully cancelled order can leave a float remainder like 3.6e-15 instead of 0.
    t = t[t["monetary"].round(2) > 0].copy()

    # Scores 1–5 by quintile. rank(method="first") breaks ties so qcut can make 5 equal groups.
    t["R"] = pd.qcut(t["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    t["F"] = pd.qcut(t["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    t["M"] = pd.qcut(t["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    t["segment"] = [_segment(r, f) for r, f in zip(t["R"], t["F"])]
    t["is_lapsed"] = t["recency_days"] > lapse_days
    return t.sort_values("monetary", ascending=False)


def segment_summary(rfm_df) -> pd.DataFrame:
    g = rfm_df.groupby("segment").agg(
        customers=("monetary", "size"),
        revenue=("monetary", "sum"),
        avg_recency_days=("recency_days", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_revenue=("monetary", "mean"),
    ).reindex(SEGMENT_ORDER)
    g["customer_share"] = g["customers"] / g["customers"].sum()
    g["revenue_share"] = g["revenue"] / g["revenue"].sum()
    return g


# Q4 ─ Revenue at risk
def revenue_at_risk(df, rfm_df) -> dict:
    snap = snapshot_date(df)
    last12 = df[df.has_customer & (df.invoice_date >= snap - pd.DateOffset(months=12))]
    rev12 = last12.groupby("customer_id")["line_revenue"].sum()
    lapsed_ids = rfm_df.index[rfm_df["is_lapsed"]]
    at_risk = rev12.reindex(lapsed_ids).fillna(0)
    at_risk = at_risk[at_risk.round(2) > 0]   # round(2): ignore float remainders of fully cancelled orders
    return {
        "customer_revenue_last12": rev12.sum(),
        "lapsed_customers_with_last12_revenue": int(at_risk.size),
        "revenue_at_risk": at_risk.sum(),
        "share_of_last12": at_risk.sum() / rev12.sum(),
    }


# Q5 ─ Revenue leakage (cancellations)
def leakage(df, by=None) -> pd.DataFrame:
    keys = [by] if by else []
    if not keys:
        gross = df.loc[~df.is_cancellation, "line_revenue"].sum()
        canc = -df.loc[df.is_cancellation, "line_revenue"].sum()
        return pd.DataFrame([{"gross_sales": gross, "cancelled": canc, "leakage_rate": canc / gross}])
    g = df.assign(gross=df.line_revenue.where(~df.is_cancellation, 0),
                  cancelled=-df.line_revenue.where(df.is_cancellation, 0))
    out = g.groupby(by)[["gross", "cancelled"]].sum()
    out["leakage_rate"] = out["cancelled"] / out["gross"]
    return out.sort_values("cancelled", ascending=False)


# Q6 ─ Revenue concentration (Pareto)
def pareto(rfm_df) -> pd.DataFrame:
    s = rfm_df["monetary"].sort_values(ascending=False)
    out = pd.DataFrame({"revenue": s})
    out["cum_revenue_share"] = s.cumsum() / s.sum()
    out["cum_customer_share"] = range(1, len(s) + 1)
    out["cum_customer_share"] = out["cum_customer_share"] / len(s)
    return out
