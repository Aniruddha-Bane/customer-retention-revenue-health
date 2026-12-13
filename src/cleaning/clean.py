"""
Cleaning pipeline for Online Retail II.

Run from the project root:
    python -m src.cleaning.clean

Every step records how many rows it touched in a cleaning log, so each decision
is visible and can be explained (see docs/methodology.md).

Output files (data/processed/):
    transactions_clean.csv  product lines: sales (+) and cancellations (-)
    non_product_lines.csv   postage, fees, adjustments, vouchers (kept for reference)
    cleaning_log.csv        one row per cleaning step
"""
import pandas as pd

from src.config import settings as cfg


def load_raw() -> pd.DataFrame:
    """Read the combined CSV (both xlsx sheets stacked, unmodified)."""
    df = pd.read_csv(
        cfg.RAW_CSV,
        dtype={"Invoice": str, "StockCode": str},   # codes contain letters
        parse_dates=["InvoiceDate"],
    )
    # Remember which sheet each row came from (needed for the overlap fix)
    df["source_sheet"] = 1
    df.loc[cfg.SHEET1_ROWS:, "source_sheet"] = 2
    return df


class CleaningLog:
    """Collects (step, rows_before, rows_after, rows_affected, reason)."""

    def __init__(self):
        self.rows = []

    def record(self, step, before, after, reason):
        self.rows.append({
            "step": step,
            "rows_before": before,
            "rows_after": after,
            "rows_affected": before - after,
            "reason": reason,
        })

    def to_frame(self):
        return pd.DataFrame(self.rows)


def clean(df: pd.DataFrame):
    log = CleaningLog()

    # 1. Sheet overlap: sheet 2 repeats 1–9 Dec 2010, already in sheet 1.
    #    Every one of those rows is an exact copy (verified), so drop sheet 2's copy.
    n = len(df)
    overlap = (df["source_sheet"] == 2) & (df["InvoiceDate"] <= cfg.SHEET1_END)
    df = df[~overlap]
    log.record("Remove sheet-overlap copies", n, len(df),
               "Sheet 2 repeats 1–9 Dec 2010 from sheet 1 (all exact copies)")

    # 2. Exact duplicate lines (same invoice, product, qty, price, time, customer).
    #    Assumption: a POS system does not create two identical lines for the same
    #    scan; treated as data-entry duplicates. Sensitivity reported in methodology.
    n = len(df)
    df = df.drop_duplicates(subset=[c for c in df.columns if c != "source_sheet"])
    log.record("Remove exact duplicate lines", n, len(df),
               "Identical invoice/product/qty/price/time/customer lines")

    # 3. Bad-debt adjustments (Invoice starts with 'A'): accounting entries, not sales.
    n = len(df)
    df = df[~df["Invoice"].str.startswith("A")]
    log.record("Remove bad-debt adjustments ('A' invoices)", n, len(df),
               "Accounting write-offs, not customer transactions")

    # 4. Split off non-product codes (postage, fees, manual, discounts, vouchers, tests).
    code = df["StockCode"]
    is_non_product = code.isin(cfg.NON_PRODUCT_CODES) | code.str.startswith(cfg.NON_PRODUCT_PREFIXES)
    non_product = df[is_non_product].copy()
    n = len(df)
    df = df[~is_non_product]
    log.record("Separate non-product lines", n, len(df),
               "Postage/fees/adjustments/vouchers are not product revenue (saved separately)")

    # 5. Non-cancellation lines with quantity <= 0: all have price 0 and no customer
    #    (stock write-offs such as 'damaged', 'lost'). Not sales.
    is_cancel = df["Invoice"].str.startswith("C")
    n = len(df)
    df = df[~((df["Quantity"] <= 0) & ~is_cancel)]
    log.record("Remove stock write-offs (qty <= 0, not cancellation)", n, len(df),
               "Inventory adjustments with price 0 and no customer")

    # 6. Zero or negative unit price on remaining lines: no revenue meaning.
    n = len(df)
    df = df[df["Price"] > 0]
    log.record("Remove price <= 0", n, len(df),
               "Free/sample items or system lines; no revenue value")

    # 7. Mis-keyed bulk orders: a huge quantity entered and cancelled for the same
    #    customer + product + quantity (e.g. 80,995 units on 2011-12-09). These are
    #    entry errors, not real sales or real cancellations, so both sides are removed.
    #    Threshold 10,000 units: the 99.99th percentile of sale quantity is far below it.
    big_cancel = df[df["Invoice"].str.startswith("C") & (df["Quantity"] <= -cfg.BULK_ERROR_QTY)]
    keys = ["Customer ID", "StockCode"]
    pairs = big_cancel.assign(Quantity=-big_cancel["Quantity"])[keys + ["Quantity"]]
    sale_side = df.reset_index().merge(pairs, on=keys + ["Quantity"])["index"]
    n = len(df)
    df = df.drop(index=sale_side.tolist() + big_cancel.index.tolist())
    log.record("Remove mis-keyed bulk orders (sale + matching cancellation)", n, len(df),
               f"Quantity >= {cfg.BULK_ERROR_QTY:,} entered then fully cancelled (entry errors)")

    # 8. Tidy columns and types
    df = df.rename(columns={
        "Invoice": "invoice", "StockCode": "stock_code", "Description": "description",
        "Quantity": "quantity", "InvoiceDate": "invoice_date", "Price": "unit_price",
        "Customer ID": "customer_id", "Country": "country",
    }).drop(columns="source_sheet")
    # Customer ID loads as float (13085.0) because of missing values -> clean text ID
    df["customer_id"] = df["customer_id"].astype("Int64").astype("string")
    df["description"] = df["description"].str.strip()
    df["stock_code"] = df["stock_code"].str.upper()
    df["is_cancellation"] = df["invoice"].str.startswith("C")
    df["has_customer"] = df["customer_id"].notna()
    df["line_revenue"] = (df["quantity"] * df["unit_price"]).round(2)

    return df.reset_index(drop=True), non_product, log.to_frame()


def main():
    cfg.DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    raw = load_raw()
    clean_df, non_product, log = clean(raw)

    clean_df.to_csv(cfg.DATA_PROCESSED / "transactions_clean.csv", index=False)
    non_product.to_csv(cfg.DATA_PROCESSED / "non_product_lines.csv", index=False)
    log.to_csv(cfg.DATA_PROCESSED / "cleaning_log.csv", index=False)

    print(log.to_string(index=False))
    print(f"\nRaw rows: {len(raw):,}  ->  clean product lines: {len(clean_df):,}")
    print(f"Lines without customer ID kept (revenue only): {(~clean_df.has_customer).sum():,}")


if __name__ == "__main__":
    main()
