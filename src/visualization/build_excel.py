"""
Build reports/retention_revenue_workbook.xlsx from the tables exported by notebook 03.

    python -m src.visualization.build_excel

Data columns are pasted values (exported from Python). Every KPI, share, flag and
segment label is an Excel FORMULA, so the workbook recalculates if an input changes
(e.g. the lapse threshold on the Assumptions sheet).
"""
import pandas as pd
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from src.config import settings as cfg

TABLES = cfg.ROOT / "reports" / "tables"
OUT = cfg.ROOT / "reports" / "retention_revenue_workbook.xlsx"

FONT = "Arial"
HEAD_FILL = PatternFill("solid", fgColor="134E4A")      # brand dark teal
INPUT_FILL = PatternFill("solid", fgColor="FFFF00")     # cells the user may change
LIGHT_ORANGE = PatternFill("solid", fgColor="FFEDD5")
GBP = '£#,##0;(£#,##0);-'
PCT = '0.0%;-0.0%;-'
INT = '#,##0;(#,##0);-'


def style_header(ws, row=1):
    for cell in ws[row]:
        if cell.value is not None:
            cell.font = Font(name=FONT, bold=True, color="FFFFFF")
            cell.fill = HEAD_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.freeze_panes = ws.cell(row=row + 1, column=1)


def set_widths(ws, widths):
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def arial_everywhere(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if c.font is None or c.font.name != FONT:
                    c.font = Font(name=FONT, bold=c.font.bold, color=c.font.color, size=c.font.size or 10)


def build():
    monthly = pd.read_csv(TABLES / "monthly_kpis.csv")
    rfm = pd.read_csv(TABLES / "rfm_customers.csv", dtype={"customer_id": str})
    country = pd.read_csv(TABLES / "leakage_by_country.csv")

    wb = Workbook()

    # ── README ──────────────────────────────────────────────────────────
    ws = wb.active
    ws.title = "README"
    lines = [
        ("Retail Customer Retention & Revenue Health: Excel workbook", True),
        ("Data: UCI Online Retail II (CC BY 4.0), cleaned in Python. Period 1 Dec 2009 – 9 Dec 2011.", False),
        ("Input data columns are values exported from Python (reports/tables/*.csv).", False),
        ("Every KPI, share, flag and segment label is an Excel formula: change the yellow cells and everything updates.", False),
        ("", False),
        ("Sheets", True),
        ("Assumptions: lapse threshold and snapshot date (yellow = editable)", False),
        ("Monthly_KPIs: revenue, orders, AOV, month-on-month change (formulas, conditional formatting)", False),
        ("Customers_RFM: one row per customer; segment and lapsed flag computed with IF formulas", False),
        ("Segment_Summary: COUNTIFS / SUMIFS / AVERAGEIFS by segment, revenue share data bars", False),
        ("Customer_Lookup: type a Customer ID → INDEX/MATCH returns its profile (plus an XLOOKUP example)", False),
        ("Leakage_Country: cancellation rate by country, highlighted when > 1.5× the overall rate", False),
        ("", False),
        ("Pivot Table (build it yourself in about 2 minutes)", True),
        ("1. Go to Customers_RFM → click any cell → Insert → PivotTable → New worksheet.", False),
        ("2. Rows: country · Columns: segment · Values: Sum of monetary (format £) and Count of customer_id.", False),
        ("3. Sort countries by total revenue, then add a slicer on is_lapsed (PivotTable Analyze → Insert Slicer).", False),
    ]
    for i, (text, bold) in enumerate(lines, start=1):
        ws.cell(row=i, column=1, value=text).font = Font(name=FONT, bold=bold, size=12 if i == 1 else 10)
    ws.column_dimensions["A"].width = 110

    # ── Assumptions ─────────────────────────────────────────────────────
    a = wb.create_sheet("Assumptions")
    a.append(["Assumption", "Value", "Source / reason"])
    a.append(["Lapse threshold (days without a purchase)", cfg.LAPSE_DAYS,
              "90th percentile of days between repeat purchases (notebook 03, Q4)"])
    a.append(["Snapshot date (\"today\" of the data)", pd.Timestamp("2011-12-10").to_pydatetime(),
              "Day after the last invoice in the dataset"])
    a.append(["Leakage highlight multiplier", 1.5, "Countries above 1.5× the overall cancellation rate are highlighted"])
    for r in (2, 3, 4):
        a.cell(row=r, column=2).fill = INPUT_FILL
        a.cell(row=r, column=2).font = Font(name=FONT, color="0000FF")
    a["B3"].number_format = "dd-mmm-yyyy"
    a["B2"].comment = Comment("Change this to test other definitions of 'lapsed' (e.g. 90 or 180).", "Analyst")
    style_header(a)
    set_widths(a, [44, 14, 80])
    LAPSE = "Assumptions!$B$2"
    MULT = "Assumptions!$B$4"

    # ── Monthly_KPIs ────────────────────────────────────────────────────
    m = wb.create_sheet("Monthly_KPIs")
    m.append(["Month", "Gross sales (£)", "Cancellations (£)", "Orders", "Active customers",
              "New customers", "Returning customers", "Net revenue (£)", "AOV (£)",
              "Net revenue MoM %", "Returning share %", "Partial month?"])
    for i, r in enumerate(monthly.itertuples(), start=2):
        m.append([r.month, round(r.gross_sales, 2), round(r.cancellations, 2), int(r.orders),
                  int(r.active_customers), int(r.new_customers), int(r.returning_customers)])
        m[f"H{i}"] = f"=B{i}+C{i}"
        m[f"I{i}"] = f"=IFERROR(B{i}/D{i},0)"
        m[f"J{i}"] = "" if i == 2 else f"=IFERROR(H{i}/H{i-1}-1,0)"
        m[f"K{i}"] = f"=IFERROR(G{i}/E{i},0)"
        m[f"L{i}"] = f'=IF(A{i}="{cfg.PARTIAL_MONTH}","Yes – data ends 9 Dec","")'
    last = len(monthly) + 1
    tot = last + 1
    m[f"A{tot}"] = "Total"
    for col in "BCDH":
        m[f"{col}{tot}"] = f"=SUM({col}2:{col}{last})"
    m[f"I{tot}"] = f"=B{tot}/D{tot}"
    for row in m.iter_rows(min_row=2, max_row=tot):
        for c in row[1:3] + row[7:9]:
            c.number_format = GBP
        for c in row[3:7]:
            c.number_format = INT
        row[9].number_format = PCT
        row[10].number_format = PCT
    for c in m[tot]:
        c.font = Font(name=FONT, bold=True)
    m.conditional_formatting.add(f"J3:J{last}", CellIsRule(operator="lessThan", formula=["-0.1"], fill=LIGHT_ORANGE))
    m.conditional_formatting.add(f"H2:H{last}", DataBarRule(start_type="min", end_type="max", color="0D9488"))
    style_header(m)
    set_widths(m, [10, 15, 16, 9, 11, 11, 12, 15, 10, 12, 12, 22])

    # ── Customers_RFM ───────────────────────────────────────────────────
    c = wb.create_sheet("Customers_RFM")
    c.append(["customer_id", "country", "last_purchase", "recency_days", "frequency", "monetary",
              "R", "F", "M", "segment", "is_lapsed", "RFM_code"])
    for i, r in enumerate(rfm.itertuples(), start=2):
        c.append([r.customer_id, r.country, pd.Timestamp(r.last_purchase).to_pydatetime(),
                  int(r.recency_days), int(r.frequency), round(r.monetary, 2), int(r.R), int(r.F), int(r.M)])
        # Same rules as src/analysis/metrics.py::_segment, written as nested IFs
        c[f"J{i}"] = (f'=IF(AND(G{i}>=4,H{i}>=4),"Champions",IF(AND(G{i}>=3,H{i}>=4),"Loyal",'
                      f'IF(AND(G{i}>=4,H{i}>=2),"Potential Loyalists",IF(AND(G{i}>=4,H{i}=1),"New Customers",'
                      f'IF(AND(G{i}<=2,H{i}>=3),"At Risk",IF(G{i}<=2,"Hibernating / Lost","Need Attention"))))))')
        c[f"K{i}"] = f'=IF(D{i}>{LAPSE},"Yes","No")'
        c[f"L{i}"] = f"=G{i}&H{i}&I{i}"
    n_last = len(rfm) + 1
    for row in c.iter_rows(min_row=2, max_row=n_last):
        row[2].number_format = "dd-mmm-yyyy"
        row[5].number_format = GBP
    style_header(c)
    set_widths(c, [12, 16, 13, 12, 10, 13, 5, 5, 5, 20, 10, 10])
    c.auto_filter.ref = f"A1:L{n_last}"
    CR = f"Customers_RFM!$J$2:$J${n_last}"           # segment column
    CM = f"Customers_RFM!$F$2:$F${n_last}"           # monetary
    CREC = f"Customers_RFM!$D$2:$D${n_last}"
    CFREQ = f"Customers_RFM!$E$2:$E${n_last}"
    CLAP = f"Customers_RFM!$K$2:$K${n_last}"

    # ── Segment_Summary ─────────────────────────────────────────────────
    s = wb.create_sheet("Segment_Summary")
    s.append(["Segment", "Customers", "Revenue (£)", "% customers", "% revenue",
              "Avg recency (days)", "Avg orders", "Lapsed customers", "Lapsed revenue (£)", "Suggested action"])
    actions = {
        "Champions": "Protect: account manager, early access, no blanket discounts",
        "Loyal": "Grow basket: cross-sell, volume-tier pricing",
        "Potential Loyalists": "Convert: second-order incentive within 30 days",
        "New Customers": "Onboard: welcome series, best-seller recommendations",
        "Need Attention": "Re-engage: personalised reminders before they lapse",
        "At Risk": "Win back first: call / targeted offer (high past value)",
        "Hibernating / Lost": "Low-cost automated win-back only",
    }
    segs = list(actions)
    for i, seg in enumerate(segs, start=2):
        s.append([seg])
        s[f"B{i}"] = f'=COUNTIFS({CR},A{i})'
        s[f"C{i}"] = f'=SUMIFS({CM},{CR},A{i})'
        s[f"D{i}"] = f"=B{i}/$B${len(segs)+2}"
        s[f"E{i}"] = f"=C{i}/$C${len(segs)+2}"
        s[f"F{i}"] = f'=IFERROR(AVERAGEIFS({CREC},{CR},A{i}),0)'
        s[f"G{i}"] = f'=IFERROR(AVERAGEIFS({CFREQ},{CR},A{i}),0)'
        s[f"H{i}"] = f'=COUNTIFS({CR},A{i},{CLAP},"Yes")'
        s[f"I{i}"] = f'=SUMIFS({CM},{CR},A{i},{CLAP},"Yes")'
        s[f"J{i}"] = actions[seg]
    t = len(segs) + 2
    s[f"A{t}"] = "Total"
    for col in "BCHI":
        s[f"{col}{t}"] = f"=SUM({col}2:{col}{t-1})"
    s[f"D{t}"] = f"=SUM(D2:D{t-1})"
    s[f"E{t}"] = f"=SUM(E2:E{t-1})"
    for row in s.iter_rows(min_row=2, max_row=t):
        row[1].number_format = INT
        row[2].number_format = GBP
        row[3].number_format = PCT
        row[4].number_format = PCT
        row[5].number_format = "0"
        row[6].number_format = "0.0"
        row[7].number_format = INT
        row[8].number_format = GBP
    for cc in s[t]:
        cc.font = Font(name=FONT, bold=True)
    s.conditional_formatting.add(f"E2:E{t-1}", DataBarRule(start_type="num", start_value=0, end_type="num",
                                                          end_value=1, color="0D9488"))
    s.conditional_formatting.add(f"I2:I{t-1}", DataBarRule(start_type="min", end_type="max", color="EA580C"))
    style_header(s)
    set_widths(s, [20, 11, 14, 11, 11, 12, 10, 12, 15, 58])

    # ── Customer_Lookup ─────────────────────────────────────────────────
    L = wb.create_sheet("Customer_Lookup")
    L["A1"] = "Customer lookup: type a Customer ID in the yellow cell"
    L["A1"].font = Font(name=FONT, bold=True, size=12)
    L["A3"] = "Customer ID"
    L["B3"] = str(rfm.iloc[0]["customer_id"])
    L["B3"].fill = INPUT_FILL
    L["B3"].font = Font(name=FONT, color="0000FF")
    L["C3"] = "← example: the top-revenue customer. Try any ID from Customers_RFM."
    dv = DataValidation(type="textLength", operator="equal", formula1="5", showErrorMessage=True,
                        errorTitle="Invalid ID", error="Customer IDs are 5 digits, e.g. 14646")
    L.add_data_validation(dv)
    dv.add("B3")
    L["B3"].number_format = "@"
    fields = [("Country", "B"), ("Last purchase", "C"), ("Days since last purchase", "D"), ("Orders", "E"),
              ("Lifetime revenue (£)", "F"), ("RFM code (R,F,M)", "L"), ("Segment", "J"), ("Lapsed?", "K")]
    for i, (label, col) in enumerate(fields, start=5):
        L[f"A{i}"] = label
        L[f"B{i}"] = (f'=IFERROR(INDEX(Customers_RFM!${col}$2:${col}${n_last},'
                      f'MATCH($B$3,Customers_RFM!$A$2:$A${n_last},0)),"Not found")')
    L["B6"].number_format = "dd-mmm-yyyy"
    L["B9"].number_format = GBP
    L["A14"] = "XLOOKUP version (Excel 2021+; same result as the Segment row above)"
    L["A14"].font = Font(name=FONT, italic=True)
    L["B14"] = f'=_xlfn.XLOOKUP($B$3,Customers_RFM!$A$2:$A${n_last},Customers_RFM!$J$2:$J${n_last},"Not found")'
    L["A16"] = "Customer's revenue rank among all customers"
    L["B16"] = f'=IFERROR(RANK(B9,{CM},0),"")'
    set_widths(L, [44, 20, 70])

    # ── Leakage_Country ─────────────────────────────────────────────────
    g = wb.create_sheet("Leakage_Country")
    g.append(["Country", "Gross sales (£)", "Cancelled (£)", "Leakage rate", "vs overall (×)"])
    for i, r in enumerate(country.itertuples(), start=2):
        g.append([r.country, round(r.gross, 2), round(r.cancelled, 2)])
        g[f"D{i}"] = f"=IFERROR(C{i}/B{i},0)"
    gl = len(country) + 1
    ov = gl + 2
    g[f"A{ov}"] = "Overall"
    g[f"B{ov}"] = f"=SUM(B2:B{gl})"
    g[f"C{ov}"] = f"=SUM(C2:C{gl})"
    g[f"D{ov}"] = f"=C{ov}/B{ov}"
    for i in range(2, gl + 1):
        g[f"E{i}"] = f"=IFERROR(D{i}/$D${ov},0)"
    for row in g.iter_rows(min_row=2, max_row=ov):
        row[1].number_format = GBP
        row[2].number_format = GBP
        row[3].number_format = PCT
        row[4].number_format = '0.0"×"'
    for cc in g[ov]:
        cc.font = Font(name=FONT, bold=True)
    # Highlight countries with meaningful sales (> £50k) AND leakage above the multiplier
    g.conditional_formatting.add(
        f"A2:E{gl}",
        FormulaRule(formula=[f"AND($B2>50000,$D2>{MULT}*$D${ov})"], fill=LIGHT_ORANGE, font=Font(bold=True)))
    g[f"A{ov+2}"] = "Highlighted = gross sales > £50k and leakage rate above the multiplier on the Assumptions sheet."
    style_header(g)
    set_widths(g, [22, 15, 14, 12, 13])

    arial_everywhere(wb)
    wb.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    build()
