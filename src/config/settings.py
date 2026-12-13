"""Project-wide paths and constants. Import from here instead of hard-coding paths."""
from pathlib import Path

# Project root = two folders above this file (src/config/settings.py -> project/)
ROOT = Path(__file__).resolve().parents[2]

DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "reports" / "figures"
DASHBOARD = ROOT / "reports" / "dashboard"

RAW_XLSX = DATA_RAW / "online_retail_II.xlsx"
RAW_CSV = DATA_RAW / "online_retail_ii_combined.csv"

# Sheet 1 of the xlsx ("Year 2009-2010") has exactly this many rows. The combined CSV
# keeps sheet order, so rows from this index onward come from sheet 2.
SHEET1_ROWS = 525_461
SHEET1_END = "2010-12-09 23:59:59"   # last day covered by sheet 1

# Stock codes that are not products: postage, fees, manual adjustments, discounts,
# vouchers and test items. Found by listing every StockCode that does not start with
# 5 digits and reading its description (see notebook 01, section "Special codes").
NON_PRODUCT_CODES = {
    "POST", "DOT", "C2", "C3", "M", "m", "D", "S", "B", "BANK CHARGES",
    "ADJUST", "ADJUST2", "AMAZONFEE", "CRUK", "TEST001", "TEST002", "GIFT",
}
NON_PRODUCT_PREFIXES = ("gift_0001_",)   # gift vouchers

# Quantity above which an entered-then-cancelled line is treated as a keying error
BULK_ERROR_QTY = 10_000

# Lapsed customer = no purchase for more than this many days. Set from the data:
# 90% of repeat purchases happen within 148 days of the previous one
# (90th percentile of inter-purchase gaps, computed in notebook 03).
LAPSE_DAYS = 148

# Dataset ends on 2011-12-09, so December 2011 is a partial month.
DATASET_END = "2011-12-09"
PARTIAL_MONTH = "2011-12"
