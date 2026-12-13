"""
Generate the Power BI project (PBIP: TMDL semantic model + PBIR report) for this repo.

    python -m src.visualization.build_powerbi_report      (after: python -m src.data.build_powerbi_model)

Writes reports/dashboard/powerbi/RetentionRevenue.pbip, which opens in Power BI Desktop.
It contains:
  - SemanticModel/  4 CSV tables loaded through Power Query (types set), star-schema relationships,
                    a marked date table, sort orders and all DAX measures (in _Measures)
  - Report/         a brand theme and 4 pages: Overview, Retention, Segments, Leakage
The CSV folder is a Power Query parameter (DataFolder), so the project works on any machine:
change it under Transform data → Manage parameters.
"""
import json
import shutil
import uuid

from src.config import settings as cfg

NAME = "RetentionRevenue"
OUT = cfg.ROOT / "reports" / "dashboard" / "powerbi"
DATA_FOLDER = str(cfg.DATA_PROCESSED / "powerbi") + "\\"
SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
V_REPORT, V_PAGE, V_VISUAL, V_PAGES, V_VERSION = "3.3.0", "2.1.0", "2.13.0", "1.1.0", "1.0.0"
# Palette validated with the dataviz checker (lightness, chroma, colour-blind separation, contrast)
PRIMARY, ACCENT, ALERT, NEUTRAL = "#1D4ED8", "#D97706", "#B91C1C", "#94A3B8"
INK, MUTED, PAGE_BG, BORDER = "#0F172A", "#64748B", "#F1F5F9", "#E2E8F0"


def tag(name):  # stable lineage tags, so regenerating doesn't create spurious diffs
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{NAME}/{name}"))


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


# ════════════════════════════════════════════════════════════════════════
# Semantic model (TMDL)
# ════════════════════════════════════════════════════════════════════════
# (column, M type, TMDL dataType, extra properties)
TABLES = {
    "fact_sales": [
        ("invoice", "type text", "string", {"summarizeBy": "none"}),
        ("stock_code", "type text", "string", {"summarizeBy": "none", "isHidden": True}),
        ("country", "type text", "string", {"summarizeBy": "none"}),
        ("invoice_date", "type datetime", "dateTime", {"summarizeBy": "none", "formatString": "yyyy-mm-dd hh:nn"}),
        ("quantity", "Int64.Type", "int64", {"summarizeBy": "sum", "formatString": "#,0"}),
        ("unit_price", "Currency.Type", "decimal", {"summarizeBy": "none", "formatString": "£#,0.00"}),
        ("line_revenue", "Currency.Type", "decimal", {"summarizeBy": "sum", "formatString": "£#,0.00"}),
        ("is_cancellation", "type logical", "boolean", {"summarizeBy": "none"}),
        ("customer_key", "type text", "string", {"summarizeBy": "none", "isHidden": True}),
        ("date", "type date", "dateTime", {"summarizeBy": "none", "formatString": "yyyy-mm-dd", "isHidden": True}),
        ("months_since_first", "Int64.Type", "int64", {"summarizeBy": "none", "formatString": "0"}),
    ],
    "dim_customer": [
        ("customer_key", "type text", "string", {"summarizeBy": "none"}),
        ("country", "type text", "string", {"summarizeBy": "none"}),
        ("recency_days", "Int64.Type", "int64", {"summarizeBy": "none", "formatString": "#,0"}),
        ("frequency", "Int64.Type", "int64", {"summarizeBy": "none", "formatString": "#,0"}),
        ("monetary", "Currency.Type", "decimal", {"summarizeBy": "none", "formatString": "£#,0"}),
        ("R", "Int64.Type", "int64", {"summarizeBy": "none"}),
        ("F", "Int64.Type", "int64", {"summarizeBy": "none"}),
        ("M", "Int64.Type", "int64", {"summarizeBy": "none"}),
        ("segment", "type text", "string", {"summarizeBy": "none", "sortByColumn": "segment_order"}),
        ("is_lapsed", "type logical", "boolean", {"summarizeBy": "none"}),
        ("cohort_month", "type text", "string", {"summarizeBy": "none"}),
        ("segment_order", "Int64.Type", "int64", {"summarizeBy": "none", "isHidden": True}),
    ],
    "dim_product": [
        ("stock_code", "type text", "string", {"summarizeBy": "none"}),
        ("product_name", "type text", "string", {"summarizeBy": "none"}),
    ],
    "dim_date": [
        ("date", "type date", "dateTime", {"summarizeBy": "none", "formatString": "yyyy-mm-dd", "isKey": True}),
        ("year", "Int64.Type", "int64", {"summarizeBy": "none", "formatString": "0"}),
        ("quarter", "type text", "string", {"summarizeBy": "none"}),
        ("month_num", "Int64.Type", "int64", {"summarizeBy": "none", "isHidden": True}),
        ("month_name", "type text", "string", {"summarizeBy": "none", "sortByColumn": "month_num"}),
        ("year_month", "type text", "string", {"summarizeBy": "none"}),
        ("weekday", "type text", "string", {"summarizeBy": "none", "sortByColumn": "weekday_num"}),
        ("weekday_num", "Int64.Type", "int64", {"summarizeBy": "none", "isHidden": True}),
        ("is_partial_month", "type logical", "boolean", {"summarizeBy": "none"}),
    ],
}

RELATIONSHIPS = [
    ("fact_sales", "customer_key", "dim_customer", "customer_key"),
    ("fact_sales", "stock_code", "dim_product", "stock_code"),
    ("fact_sales", "date", "dim_date", "date"),
]

RFM_EXCLUDED = '{ "Guest (no Customer ID)", "Net negative (excluded)" }'

# (name, DAX, format, description)
MEASURES = [
    ("Gross Sales", "CALCULATE ( SUM ( fact_sales[line_revenue] ), fact_sales[is_cancellation] = FALSE () )",
     "£#,0", "Value of all sales lines, before cancellations"),
    ("Cancelled", "- CALCULATE ( SUM ( fact_sales[line_revenue] ), fact_sales[is_cancellation] = TRUE () )",
     "£#,0", "Value of cancellation lines, shown as a positive number"),
    ("Net Revenue", "[Gross Sales] - [Cancelled]", "£#,0", "Gross sales minus cancellations"),
    ("Leakage Rate", "DIVIDE ( [Cancelled], [Gross Sales] )", "0.0%", "Cancelled ÷ gross sales"),
    ("Leakage Rate (countries ≥ £50k)", "IF ( [Gross Sales] >= 50000, [Leakage Rate] )", "0.0%",
     "Leakage rate, blank for countries with under £50k gross sales (too small to compare)"),
    ("Orders", "CALCULATE ( DISTINCTCOUNT ( fact_sales[invoice] ), fact_sales[is_cancellation] = FALSE () )",
     "#,0", "Distinct sales invoices"),
    ("AOV", "DIVIDE ( [Gross Sales], [Orders] )", "£#,0.00", "Average order value = gross sales ÷ orders"),
    ("Active Customers",
     "CALCULATE (\n    DISTINCTCOUNT ( fact_sales[customer_key] ),\n    fact_sales[is_cancellation] = FALSE (),\n"
     "    fact_sales[customer_key] <> \"GUEST\"\n)",
     "#,0", "Distinct identified customers with at least one purchase"),
    ("New Customers",
     "VAR MonthsInContext = VALUES ( dim_date[year_month] )\nRETURN\n    CALCULATE (\n        [Active Customers],\n"
     "        FILTER ( dim_customer, dim_customer[cohort_month] IN MonthsInContext )\n    )",
     "#,0", "Active customers whose first purchase month is in the selected period"),
    ("Returning Customers", "[Active Customers] - [New Customers]", "#,0", "Active customers who bought before"),
    ("Net Revenue PY", "CALCULATE ( [Net Revenue], SAMEPERIODLASTYEAR ( dim_date[date] ) )", "£#,0",
     "Net revenue in the same period last year"),
    ("Net Revenue YoY %", "DIVIDE ( [Net Revenue] - [Net Revenue PY], [Net Revenue PY] )", "0.0%",
     "Change vs the same period last year"),
    ("Customers (RFM)",
     f"CALCULATE ( COUNTROWS ( dim_customer ), KEEPFILTERS ( NOT dim_customer[segment] IN {RFM_EXCLUDED} ) )",
     "#,0", "Identified customers with positive net revenue (the RFM base)"),
    ("Share of Customer Revenue",
     # KEEPFILTERS: a Guest/net-negative row keeps its own filter, so the numerator is blank there
     f"VAR CustomerRevenue =\n    CALCULATE ( [Net Revenue], KEEPFILTERS ( NOT dim_customer[segment] IN {RFM_EXCLUDED} ) )\n"
     "VAR AllCustomerRevenue =\n    CALCULATE (\n        [Net Revenue],\n        ALL ( dim_customer ),\n"
     f"        NOT dim_customer[segment] IN {RFM_EXCLUDED}\n    )\n"
     "RETURN\n    DIVIDE ( CustomerRevenue, AllCustomerRevenue )",
     "0.0%", "Share of revenue from identified (RFM) customers; blank for guests and net-negative customers"),
    ("Lapsed Customers", "CALCULATE ( [Customers (RFM)], dim_customer[is_lapsed] = TRUE () )", "#,0",
     "RFM customers with no purchase in more than 148 days"),
    ("Avg Recency (days)",
     f"CALCULATE ( AVERAGE ( dim_customer[recency_days] ), KEEPFILTERS ( NOT dim_customer[segment] IN {RFM_EXCLUDED} ) )",
     "#,0", "Average days since last purchase"),
    ("Lifetime Revenue",
     f"CALCULATE ( SUM ( dim_customer[monetary] ), KEEPFILTERS ( NOT dim_customer[segment] IN {RFM_EXCLUDED} ) )",
     "£#,0", "Net revenue per customer over the whole period (from the RFM table)"),
    ("Revenue at Risk",
     "CALCULATE (\n    [Net Revenue],\n    dim_customer[is_lapsed] = TRUE (),\n"
     "    DATESBETWEEN ( dim_date[date], DATE ( 2010, 12, 10 ), DATE ( 2011, 12, 9 ) )\n)",
     "£#,0", "Last-12-months net revenue from customers who are now lapsed"),
    # Display measures for tables: a literal "K" suffix reads the same in every Windows locale
    ("Lifetime Revenue (£K)", "DIVIDE ( [Lifetime Revenue], 1000 )", '£#,0.0"K"', "Lifetime revenue in £ thousands (table display)"),
    ("Gross Sales (£K)", "DIVIDE ( [Gross Sales], 1000 )", '£#,0.0"K"', "Gross sales in £ thousands (table display)"),
    ("Cancelled (£K)", "DIVIDE ( [Cancelled], 1000 )", '£#,0.0"K"', "Cancelled value in £ thousands (table display)"),
    ("Cohort Size",
     "CALCULATE (\n    [Active Customers],\n    REMOVEFILTERS ( fact_sales[months_since_first] ),\n"
     "    fact_sales[months_since_first] = 0\n)",
     "#,0", "Customers whose first purchase month is the cohort month"),
    ("Retention %",
     "VAR MonthsSince = SELECTEDVALUE ( fact_sales[months_since_first] )\nRETURN\n"
     "    IF ( MonthsSince >= 1 && MonthsSince <= 12, DIVIDE ( [Active Customers], [Cohort Size] ) )",
     "0%", "Share of a cohort buying again N months after the first purchase (months 1–12)"),
]


def m_partition(table, cols):
    types = ", ".join(f'{{"{c}", {t}}}' for c, t, _, _ in cols)
    return (
        "let\n"
        f'    Source = Csv.Document(File.Contents(DataFolder & "{table}.csv"), '
        '[Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),\n'
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),\n"
        f'    Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")\n'
        "in\n"
        "    Typed"
    )


def indent(text, tabs):
    return "\n".join("\t" * tabs + line if line else line for line in text.split("\n"))


def tmdl_table(table, cols):
    lines = [f"table {table}", f"\tlineageTag: {tag(table)}"]
    if table == "dim_date":
        lines.append("\tdataCategory: Time")
    lines.append("")
    for col, _, dtype, props in cols:
        lines.append(f"\tcolumn {col}")
        lines.append(f"\t\tdataType: {dtype}")
        if props.get("isKey"):
            lines.append("\t\tisKey")
        if props.get("isHidden"):
            lines.append("\t\tisHidden")
        if "formatString" in props:
            lines.append(f"\t\tformatString: {props['formatString']}")
        lines.append(f"\t\tlineageTag: {tag(table + '.' + col)}")
        lines.append(f"\t\tsummarizeBy: {props['summarizeBy']}")
        lines.append(f"\t\tsourceColumn: {col}")
        if "sortByColumn" in props:
            lines.append(f"\t\tsortByColumn: {props['sortByColumn']}")
        lines.append("")
        lines.append("\t\tannotation SummarizationSetBy = User")
        lines.append("")
    lines.append(f"\tpartition {table} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    lines.append(indent(m_partition(table, cols), 4))
    lines.append("")
    lines.append("\tannotation PBI_ResultType = Table")
    return "\n".join(lines) + "\n"


def tmdl_measures():
    lines = ["table _Measures", f"\tlineageTag: {tag('_Measures')}", ""]
    for name, dax, fmt, desc in MEASURES:
        lines.append(f"\t/// {desc}")
        lines.append(f"\tmeasure '{name}' =")
        lines.append(indent(dax, 3))
        lines.append(f"\t\tformatString: {fmt}")
        lines.append(f"\t\tlineageTag: {tag('measure.' + name)}")
        lines.append("")
    lines += [
        "\tcolumn Value",
        "\t\tdataType: double",
        "\t\tisHidden",
        f"\t\tlineageTag: {tag('_Measures.Value')}",
        "\t\tsummarizeBy: none",
        "\t\tsourceColumn: Value",
        "",
        "\t\tannotation SummarizationSetBy = User",
        "",
        "\tpartition _Measures = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        "\t\t\t\t    Source = #table(type table [Value = number], {})",
        "\t\t\t\tin",
        "\t\t\t\t    Source",
        "",
        "\tannotation PBI_ResultType = Table",
    ]
    return "\n".join(lines) + "\n"


def build_model(root):
    d = root / f"{NAME}.SemanticModel"
    write_json(d / "definition.pbism", {"version": "4.2", "settings": {}})
    write(d / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1600\n")
    order = ["DataFolder", *TABLES, "_Measures"]
    model = [
        "model Model",
        "\tculture: en-US",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-US",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
        f"annotation PBI_QueryOrder = {json.dumps(order)}",
        "",
        "annotation __PBI_TimeIntelligenceEnabled = 0",
        "",
        *[f"ref table {t}" for t in [*TABLES, "_Measures"]],
        "",
    ]
    write(d / "definition" / "model.tmdl", "\n".join(model))
    expr = (
        f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", '
        "IsParameterQueryRequired = true]\n"
        f"\tlineageTag: {tag('DataFolder')}\n\n"
        "\tannotation PBI_ResultType = Text\n"
    )
    write(d / "definition" / "expressions.tmdl", expr)
    for t, cols in TABLES.items():
        write(d / "definition" / "tables" / f"{t}.tmdl", tmdl_table(t, cols))
    write(d / "definition" / "tables" / "_Measures.tmdl", tmdl_measures())
    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel += [f"relationship {tag(f'rel.{ft}.{fc}')}", f"\tfromColumn: {ft}.{fc}", f"\ttoColumn: {tt}.{tc}", ""]
    write(d / "definition" / "relationships.tmdl", "\n".join(rel))


# ════════════════════════════════════════════════════════════════════════
# Report (PBIR)
# ════════════════════════════════════════════════════════════════════════
def lit(v):
    """Power BI literal expression: strings in single quotes, numbers with D suffix, booleans plain."""
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hex_):
    return {"solid": {"color": lit(hex_)}}


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def meas(name):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": name}}


def proj(field, display=None, fmt=None):
    kind = "Measure" if "Measure" in field else "Column"
    ent = field[kind]["Expression"]["SourceRef"]["Entity"]
    prop = field[kind]["Property"]
    p = {"field": field, "queryRef": f"{ent}.{prop}", "nativeQueryRef": prop}
    if display:
        p["displayName"] = display
    if fmt:
        p["format"] = fmt
    return p


# Card display units (Power BI's own scaling works in every Windows locale; custom ',,' scaling does not)
MILLIONS, THOUSANDS, NONE = 1e6, 1e3, 1.0


def container_objects(title=None, subtitle=None):
    t = {"show": lit(bool(title))}
    if title:
        t.update({"text": lit(title), "fontSize": lit(12), "bold": lit(True), "fontColor": color(INK)})
    o = {"title": [{"properties": t}]}
    if subtitle:
        o["subTitle"] = [{"properties": {"show": lit(True), "text": lit(subtitle), "fontSize": lit(9),
                                         "fontColor": color(MUTED)}}]
    return o


def visual(name, vtype, pos, roles=None, title=None, subtitle=None, objects=None, sort=None, z=0):
    x, y, w, h = pos
    v = {"visualType": vtype}
    if roles is not None:
        q = {"queryState": {role: {"projections": ps} for role, ps in roles.items()}}
        if sort:
            q["sortDefinition"] = {"sort": [{"field": f, "direction": d} for f, d in sort], "isDefaultSort": False}
        v["query"] = q
    if objects:
        v["objects"] = objects
    v["visualContainerObjects"] = container_objects(title, subtitle)
    return name, {
        "$schema": f"{SCHEMA}/visualContainer/{V_VISUAL}/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": v,
    }


def card(name, measure, pos, label=None, units=NONE, decimals=1):
    labels = {"fontSize": lit(22), "color": color(INK), "labelDisplayUnits": lit(float(units))}
    if units != NONE:  # one decimal on scaled values: £18.9M, not £19M
        labels["labelPrecision"] = {"expr": {"Literal": {"Value": f"{decimals}L"}}}
    return visual(name, "card", pos, {"Values": [proj(meas(measure), label)]},
                  objects={"labels": [{"properties": labels}],
                           "categoryLabels": [{"properties": {"show": lit(True), "fontSize": lit(10), "color": color(MUTED)}}]})


def textbox(name, pos, paragraphs, z=0):
    """paragraphs: list of (text, style dict) tuples, one per paragraph."""
    paras = [{"textRuns": [{"value": t, "textStyle": s}]} for t, s in paragraphs]
    _, vis = visual(name, "textbox", pos, objects={"general": [{"properties": {"paragraphs": paras}}]}, z=z)
    vis["visual"]["visualContainerObjects"]["background"] = [{"properties": {"show": lit(False)}}]
    vis["visual"]["visualContainerObjects"]["border"] = [{"properties": {"show": lit(False)}}]
    return name, vis


H1 = {"fontWeight": "bold", "fontSize": "20pt", "color": INK}
SUB = {"fontSize": "11pt", "color": MUTED}
BODY = {"fontSize": "11pt", "color": INK}
BOLD = {"fontSize": "11pt", "color": INK, "fontWeight": "bold"}


def header(page, title, subtitle):
    return textbox(f"{page}_header", (24, 8, 1232, 72), [(title, H1), (subtitle, SUB)])


def labels_on():
    return {"labels": [{"properties": {"show": lit(True)}}]}


def fill(hex_):
    return {"dataPoint": [{"properties": {"fill": color(hex_)}}]}


YM, SEG = col("dim_date", "year_month"), col("dim_customer", "segment")


def pages():
    P = {}
    # ── 1 Overview ─────────────────────────────────────────────────────
    v = [header("ov", "Retail Revenue Health: Overview",
                "UK online gift retailer · Dec 2009 – Dec 2011 · Dec 2011 is a partial month (data ends 9 Dec)")]
    for i, (m_, lab, fmt) in enumerate([("Net Revenue", None, MILLIONS), ("Orders", None, NONE),
                                        ("AOV", "Avg order value", NONE), ("Active Customers", None, NONE),
                                        ("Leakage Rate", "Leakage rate (cancelled / gross)", NONE)]):
        v.append(card(f"ov_card{i}", m_, (24 + i * 248, 92, 232, 96), lab, fmt))
    v.append(visual("ov_revenue", "lineChart", (24, 204, 820, 248),
                    {"Category": [proj(YM, "Month")], "Y": [proj(meas("Net Revenue"))]},
                    "Net revenue by month", "Peaks every Sep–Nov; Dec 2011 is partial",
                    {"dataPoint": [{"properties": {"fill": color(PRIMARY)}}]}, sort=[(YM, "Ascending")]))
    v.append(visual("ov_year", "slicer", (864, 204, 392, 116), {"Values": [proj(col("dim_date", "year"), "Year")]},
                    "Year", objects={"data": [{"properties": {"mode": lit("Basic")}}],
                                     "selection": [{"properties": {"singleSelect": lit(False)}}]}))
    v.append(visual("ov_country", "slicer", (864, 336, 392, 116), {"Values": [proj(col("fact_sales", "country"), "Country")]},
                    "Country", objects={"data": [{"properties": {"mode": lit("Dropdown")}}]}))
    v.append(visual("ov_newret", "columnChart", (24, 468, 1232, 236),
                    {"Category": [proj(YM, "Month")],
                     "Y": [proj(meas("Returning Customers")), proj(meas("New Customers"))]},
                    "Active customers by month: returning vs new",
                    "Growth comes from returning customers; new-customer numbers fell in 2011",
                    sort=[(YM, "Ascending")]))
    P["overview"] = ("Overview", v)

    # ── 2 Retention ────────────────────────────────────────────────────
    v = [header("rt", "Customer Retention by Cohort",
                "Cohort = month of a customer's first purchase · cell = share of the cohort buying again N months later")]
    v.append(visual("rt_matrix", "pivotTable", (24, 92, 900, 612),
                    {"Rows": [proj(col("dim_customer", "cohort_month"), "Cohort (first purchase)")],
                     "Columns": [proj(col("fact_sales", "months_since_first"), "Months since first purchase")],
                     "Values": [proj(meas("Retention %"))]},
                    "Retention % by cohort and month",
                    objects={
                        "values": [{
                            "properties": {"backColor": {"solid": {"color": {"expr": {"FillRule": {
                                "Input": meas("Retention %"),
                                "FillRule": {"linearGradient2": {
                                    "min": {"color": {"Literal": {"Value": "'#FFFFFF'"}}},
                                    "max": {"color": {"Literal": {"Value": f"'{PRIMARY}'"}}},
                                    "nullColoringStrategy": {"strategy": {"Literal": {"Value": "'noColor'"}}}}}}}}}}},
                            "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}],
                                         "metadata": "_Measures.Retention %"}}],
                        "subTotals": [{"properties": {"rowSubtotals": lit(False), "columnSubtotals": lit(False)}}],
                    },
                    sort=[(col("dim_customer", "cohort_month"), "Ascending")]))
    # Visual-level filter: months 1–12 only (drops month 0, cancellation offsets and the blank cohort)
    msf_ref = {"Column": {"Expression": {"SourceRef": {"Source": "f"}}, "Property": "months_since_first"}}
    v[-1][1]["filterConfig"] = {"filters": [{
        "name": "rt_months_1_12",
        "field": col("fact_sales", "months_since_first"),
        "type": "Advanced",
        "filter": {"Version": 2,
                   "From": [{"Name": "f", "Entity": "fact_sales", "Type": 0}],
                   "Where": [{"Condition": {"And": {
                       "Left": {"Comparison": {"ComparisonKind": 2, "Left": msf_ref, "Right": {"Literal": {"Value": "1L"}}}},
                       "Right": {"Comparison": {"ComparisonKind": 4, "Left": msf_ref, "Right": {"Literal": {"Value": "12L"}}}},
                   }}}]},
    }]}
    v.append(textbox("rt_notes", (944, 92, 312, 612), [
        ("What this shows", BOLD),
        ("Read across a row: of the customers who first bought in that month, what share bought again 1, 2 … 12 months later.", BODY),
        (" ", BODY),
        ("Key findings (notebook 03)", BOLD),
        ("• On average about 1 in 5 customers buys again in any given later month: month 1 = 20.4%, month 3 = 20.7%, month 6 = 16.8%.", BODY),
        ("• The Dec 2009 cohort is unusually loyal because it holds long-standing customers whose earlier history is not in the data.", BODY),
        ("• Customers acquired in Q4 2010 returned less often: 39.8% came back within 6 months vs 62.0% for Jan–Sep 2010.", BODY),
        (" ", BODY),
        ("Later cohorts have fewer months of history, so their rows end early.", SUB),
    ]))
    P["retention"] = ("Retention", v)

    # ── 3 Segments ─────────────────────────────────────────────────────
    v = [header("sg", "RFM Segments & Revenue at Risk",
                "RFM = Recency, Frequency, Monetary scores (1–5) · lapsed = no purchase in more than 148 days (90th percentile of purchase gaps)")]
    v.append(card("sg_card0", "Customers (RFM)", (24, 92, 300, 80), "Customers (RFM base)"))
    v.append(card("sg_card1", "Lapsed Customers", (340, 92, 300, 80), "Lapsed customers (> 148 days)"))
    v.append(card("sg_card2", "Revenue at Risk", (656, 92, 300, 80), "Revenue at risk (last 12 months)", THOUSANDS))
    v.append(card("sg_card3", "Lifetime Revenue", (972, 92, 284, 80), "Lifetime revenue (RFM customers)", MILLIONS))
    seg_filter_note = "Guest and net-negative rows have no RFM segment"
    v.append(visual("sg_customers", "barChart", (24, 184, 608, 262),
                    {"Category": [proj(SEG, "Segment")], "Y": [proj(meas("Customers (RFM)"), "Customers")]},
                    "Customers by segment", seg_filter_note,
                    {**labels_on(), **fill(NEUTRAL)}, sort=[(SEG, "Ascending")]))
    v.append(visual("sg_share", "barChart", (648, 184, 608, 262),
                    {"Category": [proj(SEG, "Segment")], "Y": [proj(meas("Share of Customer Revenue"), "Share of revenue")]},
                    "Share of customer revenue by segment", "Champions: 25% of customers, 70% of customer revenue",
                    {**labels_on(), **fill(PRIMARY)}, sort=[(SEG, "Ascending")]))
    v.append(visual("sg_table", "tableEx", (24, 458, 1232, 254),
                    {"Values": [proj(SEG, "Segment"), proj(meas("Customers (RFM)"), "Customers"),
                                proj(meas("Lifetime Revenue (£K)"), "Lifetime revenue"),
                                proj(meas("Share of Customer Revenue"), "Share of revenue"),
                                proj(meas("Avg Recency (days)"), "Avg days since last order"),
                                proj(meas("Lapsed Customers"), "Lapsed")]},
                    "Segment summary", sort=[(SEG, "Ascending")]))
    P["segments"] = ("Segments", v)

    # ── 4 Leakage ──────────────────────────────────────────────────────
    v = [header("lk", "Revenue Leakage (Cancellations)",
                "Leakage = cancelled value / gross sales · bulk mis-keyed orders were removed during cleaning")]
    for i, (m_, lab, fmt) in enumerate([("Gross Sales", None, MILLIONS), ("Cancelled", "Cancelled value", THOUSANDS),
                                        ("Leakage Rate", "Leakage rate", NONE)]):
        v.append(card(f"lk_card{i}", m_, (24 + i * 416, 92, 400, 96), lab, fmt))
    v.append(visual("lk_country", "barChart", (24, 204, 608, 500),
                    {"Category": [proj(col("fact_sales", "country"), "Country")],
                     "Y": [proj(meas("Leakage Rate (countries ≥ £50k)"), "Leakage rate")]},
                    "Leakage rate by country", "Countries with at least £50k gross sales; Spain's rate comes mostly from one customer",
                    {**labels_on(), **fill(ALERT)},
                    sort=[(meas("Leakage Rate (countries ≥ £50k)"), "Descending")]))
    v.append(visual("lk_products", "tableEx", (648, 204, 608, 500),
                    {"Values": [proj(col("dim_product", "product_name"), "Product"),
                                proj(meas("Cancelled (£K)"), "Cancelled"),
                                proj(meas("Gross Sales (£K)"), "Gross sales"),
                                proj(meas("Leakage Rate"), "Leakage rate")]},
                    "Products by cancelled value", "Sorted by cancelled value (largest first)",
                    sort=[(meas("Cancelled (£K)"), "Descending")]))  # sort field must be a projected measure
    P["leakage"] = ("Leakage", v)
    return P


THEME = {
    "name": "RetentionProfessional",
    "dataColors": [PRIMARY, ACCENT, ALERT, NEUTRAL, "#0EA5E9", "#7C3AED", "#059669", "#DB2777"],
    "foreground": INK, "background": "#FFFFFF", "tableAccent": PRIMARY,
    "textClasses": {
        "callout": {"fontFace": "Segoe UI Semibold", "color": INK},
        "title": {"fontFace": "Segoe UI Semibold", "color": INK, "fontSize": 12},
        "header": {"fontFace": "Segoe UI Semibold", "color": INK},
        "label": {"fontFace": "Segoe UI", "color": INK, "fontSize": 10},
    },
    "visualStyles": {
        "page": {"*": {"background": [{"color": {"solid": {"color": PAGE_BG}}, "transparency": 0}]}},
        "*": {"*": {
            "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 0}],
            "border": [{"show": True, "color": {"solid": {"color": BORDER}}, "radius": 8}],
            "subTitle": [{"color": {"solid": {"color": MUTED}}}],
        }},
        # Larger, readable text in tables and the cohort matrix
        **{vt: {"*": {"values": [{"fontSize": 11}], "columnHeaders": [{"fontSize": 11, "bold": True}],
                      "rowHeaders": [{"fontSize": 11}], "total": [{"fontSize": 11}]}}
           for vt in ("tableEx", "pivotTable")},
    },
}


def build_report(root):
    d = root / f"{NAME}.Report"
    write_json(d / "definition.pbir", {"version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    df = d / "definition"
    write_json(df / "version.json", {"$schema": f"{SCHEMA}/versionMetadata/{V_VERSION}/schema.json", "version": "2.0.0"})
    theme_file = "RetentionProfessional.json"
    write_json(d / "StaticResources" / "RegisteredResources" / theme_file, THEME)
    write_json(df / "report.json", {
        "$schema": f"{SCHEMA}/report/{V_REPORT}/schema.json",
        "themeCollection": {"customTheme": {
            "name": theme_file, "reportVersionAtImport": {"visual": V_VISUAL, "page": V_PAGE, "report": V_REPORT},
            "type": "RegisteredResources"}},
        "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources",
                              "items": [{"name": theme_file, "path": theme_file, "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True},
    })
    P = pages()
    write_json(df / "pages" / "pages.json", {"$schema": f"{SCHEMA}/pagesMetadata/{V_PAGES}/schema.json",
                                             "pageOrder": list(P), "activePageName": next(iter(P))})
    for pid, (display, visuals) in P.items():
        write_json(df / "pages" / pid / "page.json", {
            "$schema": f"{SCHEMA}/page/{V_PAGE}/schema.json", "name": pid, "displayName": display,
            "displayOption": "FitToPage", "height": 720, "width": 1280})
        for vname, vjson in visuals:
            write_json(df / "pages" / pid / "visuals" / vname / "visual.json", vjson)


def main():
    if OUT.exists():  # generated folder only: keep Power BI's local cache (.pbi) of a previous refresh
        for p in OUT.glob(f"{NAME}.*"):
            if p.is_dir():
                for sub in p.iterdir():
                    if sub.name != ".pbi":
                        shutil.rmtree(sub) if sub.is_dir() else sub.unlink()
    write_json(OUT / f"{NAME}.pbip", {
        "version": "1.0", "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    build_model(OUT)
    build_report(OUT)
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"wrote {n} files under {OUT}")


if __name__ == "__main__":
    main()
