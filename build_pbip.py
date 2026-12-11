"""
Builds a Power BI Project (PBIP) for the retail sales data in ./data:

  powerbi/SalesDashboard.pbip                 <- open this in Power BI Desktop
  powerbi/SalesDashboard.SemanticModel/       <- data model (TMDL): tables, M queries, relationships, DAX measures
  powerbi/SalesDashboard.Report/              <- report (PBIR): 5 pages of visuals

Run:  python build_pbip.py      (re-running overwrites the two folders above)
"""

import json
import re
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).parent
DATA = (ROOT / "data").resolve()
OUT = ROOT / "powerbi"
NAME = "SalesDashboard"
SM = OUT / f"{NAME}.SemanticModel"
RP = OUT / f"{NAME}.Report"
BASE_THEME_DIR = Path(r"C:\Program Files\Microsoft Power BI Desktop\bin\WebView2Resources\minerva\SHAREDRESOURCES\BASETHEMES")
BASE_THEME = "CY24SU10"

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/"
uid = lambda: str(uuid.uuid4())


def q(name):
    """Quote a TMDL object name when needed."""
    return name if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) else "'" + name.replace("'", "''") + "'"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def write_json(path, obj):
    write(path, json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


# =====================================================================================
# SEMANTIC MODEL
# =====================================================================================
M_TYPE = {"string": "type text", "int64": "Int64.Type", "double": "type number",
          "decimal": "Currency.Type", "dateTime": "type date"}
FMT = {"decimal": "\\$#,0.00", "dateTime": "yyyy-mm-dd"}

S, I, D, C, T = "string", "int64", "double", "decimal", "dateTime"
CSV_TABLES = {
    "Sales": [("OrderLineID", S), ("OrderID", S), ("OrderDate", T), ("ShipDate", T), ("CustomerID", S),
              ("ProductID", S), ("StoreID", S), ("Channel", S), ("PaymentMethod", S), ("Quantity", I),
              ("UnitPrice", C), ("DiscountPct", D), ("GrossAmount", C), ("SalesAmount", C),
              ("CostAmount", C), ("Profit", C)],
    "Products": [("ProductID", S), ("ProductName", S), ("Category", S), ("SubCategory", S), ("Brand", S),
                 ("Tier", S), ("ListPrice", C), ("UnitCost", C)],
    "Customers": [("CustomerID", S), ("CustomerName", S), ("Segment", S), ("Gender", S), ("AgeGroup", S),
                  ("City", S), ("State", S), ("Region", S), ("HomeStoreID", S), ("SignupDate", T)],
    "Stores": [("StoreID", S), ("StoreName", S), ("City", S), ("State", S), ("Region", S), ("OpenDate", T),
               ("StoreType", S)],
    "Returns": [("ReturnID", S), ("OrderLineID", S), ("ReturnDate", T), ("ReturnReason", S), ("RefundAmount", C)],
    "Targets": [("MonthStart", T), ("Region", S), ("TargetSales", C)],
}

# Extra steps appended to a CSV query: (M step, new columns added)
EXTRA_STEPS = {
    "Sales": ([
        'Band = Table.AddColumn(Typed, "Discount Band", each if [DiscountPct] = 0 then "0%" '
        'else if [DiscountPct] <= 0.1 then "1-10%" else if [DiscountPct] <= 0.2 then "11-20%" '
        'else "Over 20%", type text)',
        'BandOrder = Table.AddColumn(Band, "Discount Band Order", each if [DiscountPct] = 0 then 1 '
        'else if [DiscountPct] <= 0.1 then 2 else if [DiscountPct] <= 0.2 then 3 else 4, Int64.Type)',
        'Ship = Table.AddColumn(BandOrder, "Days to Ship", each Duration.Days([ShipDate] - [OrderDate]), Int64.Type)',
    ], [("Discount Band", S), ("Discount Band Order", I), ("Days to Ship", I)]),
}

HIDDEN = {("Sales", "ProductID"), ("Sales", "CustomerID"), ("Sales", "StoreID"), ("Sales", "OrderLineID"),
          ("Sales", "Discount Band Order"), ("Returns", "OrderLineID"), ("Targets", "Region"),
          ("Targets", "MonthStart"), ("Stores", "Region"), ("Date", "Month Number"),
          ("Date", "Weekday Number")}
SORT_BY = {("Sales", "Discount Band"): "Discount Band Order", ("Date", "Month"): "Month Number",
           ("Date", "Weekday"): "Weekday Number"}
SUMMARIZE = {"Quantity": "sum", "Days to Ship": "average"}


def csv_query(table, cols):
    types = ", ".join(f'{{"{c}", {M_TYPE[t]}}}' for c, t in cols)
    steps = [
        f'Source = Csv.Document(File.Contents(DataFolder & "{table}.csv"), '
        f'[Delimiter = ",", Columns = {len(cols)}, Encoding = 65001, QuoteStyle = QuoteStyle.Csv])',
        "Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true])",
        f'Typed = Table.TransformColumnTypes(Promoted, {{{types}}}, "en-US")',
    ]
    extra, _ = EXTRA_STEPS.get(table, ([], []))
    steps += extra
    last = steps[-1].split(" = ")[0]
    return steps, last


DATE_STEPS = [
    "StartDate = #date(2024, 1, 1)",
    "EndDate = #date(2025, 12, 31)",
    "Dates = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0))",
    "Base = Table.FromList(Dates, Splitter.SplitByNothing(), type table [Date = date])",
    'Year = Table.AddColumn(Base, "Year", each Date.Year([Date]), Int64.Type)',
    'Quarter = Table.AddColumn(Year, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text)',
    'MonthNo = Table.AddColumn(Quarter, "Month Number", each Date.Month([Date]), Int64.Type)',
    'Month = Table.AddColumn(MonthNo, "Month", each Date.ToText([Date], [Format = "MMM", Culture = "en-US"]), type text)',
    'YearMonth = Table.AddColumn(Month, "Year-Month", each Date.ToText([Date], [Format = "yyyy-MM", Culture = "en-US"]), type text)',
    'MonthStart = Table.AddColumn(YearMonth, "Month Start", each Date.StartOfMonth([Date]), type date)',
    'Weekday = Table.AddColumn(MonthStart, "Weekday", each Date.ToText([Date], [Format = "ddd", Culture = "en-US"]), type text)',
    'WeekdayNo = Table.AddColumn(Weekday, "Weekday Number", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type)',
]
DATE_COLS = [("Date", T), ("Year", I), ("Quarter", S), ("Month Number", I), ("Month", S),
             ("Year-Month", S), ("Month Start", T), ("Weekday", S), ("Weekday Number", I)]

# ------------------------------------------------------------------ measures
# (name, folder, format, DAX)
CUR, CUR2, PCT, INT = "\\$#,0", "\\$#,0.00", "0.0%", "#,0"
MEASURES = [
    ("Total Sales", "Core", CUR, "SUM ( Sales[SalesAmount] )"),
    ("Total Cost", "Core", CUR, "SUM ( Sales[CostAmount] )"),
    ("Total Profit", "Core", CUR, "SUM ( Sales[Profit] )"),
    ("Profit Margin %", "Core", PCT, "DIVIDE ( [Total Profit], [Total Sales] )"),
    ("Orders", "Core", INT, "DISTINCTCOUNT ( Sales[OrderID] )"),
    ("Units Sold", "Core", INT, "SUM ( Sales[Quantity] )"),
    ("Avg Order Value", "Core", CUR2, "DIVIDE ( [Total Sales], [Orders] )"),
    ("Active Customers", "Core", INT, "DISTINCTCOUNT ( Sales[CustomerID] )"),

    ("Discount Amount", "Discounts", CUR, "SUM ( Sales[GrossAmount] ) - SUM ( Sales[SalesAmount] )"),
    ("Effective Discount %", "Discounts", PCT, "DIVIDE ( [Discount Amount], SUM ( Sales[GrossAmount] ) )"),
    ("Loss-Making Lines %", "Discounts", PCT,
     "DIVIDE (\n    COUNTROWS ( FILTER ( Sales, Sales[Profit] < 0 ) ),\n    COUNTROWS ( Sales )\n)"),

    ("Sales LY", "Time", CUR, "CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )"),
    ("Sales YoY %", "Time", PCT,
     "IF (\n    HASONEVALUE ( 'Date'[Year] ),\n    DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )\n)"),
    ("Profit LY", "Time", CUR, "CALCULATE ( [Total Profit], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )"),
    ("Profit YoY %", "Time", PCT,
     "IF (\n    HASONEVALUE ( 'Date'[Year] ),\n    DIVIDE ( [Total Profit] - [Profit LY], [Profit LY] )\n)"),
    ("Sales YTD", "Time", CUR, "TOTALYTD ( [Total Sales], 'Date'[Date] )"),
    ("Sales Rolling 3M", "Time", CUR,
     "CALCULATE (\n    [Total Sales],\n    DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -3, MONTH )\n)"),

    ("Target Sales", "Targets", CUR, "SUM ( Targets[TargetSales] )"),
    ("Variance to Target", "Targets", CUR, "[Total Sales] - [Target Sales]"),
    ("Target Attainment %", "Targets", PCT, "DIVIDE ( [Total Sales], [Target Sales] )"),
    ("Target Status", "Targets", None,
     "VAR a = [Target Attainment %]\nRETURN\n    SWITCH (\n        TRUE (),\n        ISBLANK ( a ), BLANK (),\n"
     "        a >= 1, \"✔ On target\",\n        a >= 0.9, \"! Near target\",\n        \"✖ Below target\"\n    )"),

    ("Online Sales", "Channel", CUR, "CALCULATE ( [Total Sales], Sales[Channel] = \"Online\" )"),
    ("Online Share %", "Channel", PCT,
     "DIVIDE ( [Online Sales], CALCULATE ( [Total Sales], REMOVEFILTERS ( Sales[Channel] ) ) )"),

    ("New Customers", "Customers", INT,
     "VAR PeriodStart = MIN ( 'Date'[Date] )\nVAR PeriodEnd = MAX ( 'Date'[Date] )\nRETURN\n    COUNTROWS (\n"
     "        FILTER (\n            VALUES ( Sales[CustomerID] ),\n            VAR FirstPurchase =\n"
     "                CALCULATE ( MIN ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )\n"
     "            RETURN FirstPurchase >= PeriodStart && FirstPurchase <= PeriodEnd\n        )\n    )"),
    ("Repeat Customers", "Customers", INT,
     "COUNTROWS (\n    FILTER ( VALUES ( Sales[CustomerID] ), CALCULATE ( DISTINCTCOUNT ( Sales[OrderID] ) ) > 1 )\n)"),
    ("Repeat Customer %", "Customers", PCT, "DIVIDE ( [Repeat Customers], [Active Customers] )"),
    ("Sales per Customer", "Customers", CUR, "DIVIDE ( [Total Sales], [Active Customers] )"),
    ("Customer Sales Rank", "Customers", INT,
     "IF (\n    ISINSCOPE ( Customers[CustomerID] ),\n"
     "    RANKX ( ALLSELECTED ( Customers[CustomerID] ), [Total Sales], , DESC )\n)"),
    ("Top 20 Customer Sales", "Customers", CUR, "IF ( [Customer Sales Rank] <= 20, [Total Sales] )"),
    ("Top 20 Customer Orders", "Customers", INT, "IF ( [Customer Sales Rank] <= 20, [Orders] )"),

    ("Returned Lines", "Returns", INT, "COUNTROWS ( Returns )"),
    ("Return Rate %", "Returns", PCT, "DIVIDE ( [Returned Lines], COUNTROWS ( Sales ) )"),
    ("Refund Amount", "Returns", CUR, "SUM ( Returns[RefundAmount] )"),
    ("Net Sales After Returns", "Returns", CUR, "[Total Sales] - [Refund Amount]"),

    ("Product Sales Rank", "Products", INT,
     "IF (\n    ISINSCOPE ( Products[ProductName] ),\n"
     "    RANKX ( ALLSELECTED ( Products[ProductName] ), [Total Sales], , DESC, DENSE )\n)"),
    ("Top 10 Product Sales", "Products", CUR, "IF ( [Product Sales Rank] <= 10, [Total Sales] )"),
]

RELATIONSHIPS = [  # (many side, one side)
    ("Sales", "OrderDate", "Date", "Date"),
    ("Sales", "ProductID", "Products", "ProductID"),
    ("Sales", "CustomerID", "Customers", "CustomerID"),
    ("Sales", "StoreID", "Stores", "StoreID"),
    ("Returns", "OrderLineID", "Sales", "OrderLineID"),
    ("Stores", "Region", "Regions", "Region"),
    ("Targets", "Region", "Regions", "Region"),
    ("Targets", "MonthStart", "Date", "Date"),
]


def tmdl_column(table, name, dtype, key=False):
    lines = [f"\tcolumn {q(name)}", f"\t\tdataType: {dtype}"]
    if key:
        lines.append("\t\tisKey")
    if dtype in FMT:
        lines.append(f"\t\tformatString: {FMT[dtype]}")
    if (table, name) in HIDDEN:
        lines.append("\t\tisHidden")
    lines.append(f"\t\tlineageTag: {uid()}")
    if (table, name) in SORT_BY:
        lines.append(f"\t\tsortByColumn: {q(SORT_BY[(table, name)])}")
    lines.append(f"\t\tsummarizeBy: {SUMMARIZE.get(name, 'sum' if dtype == C else 'none')}")
    lines.append(f"\t\tsourceColumn: {name}")
    lines.append("")
    lines.append("\t\tannotation SummarizationSetBy = Automatic")
    if dtype == T:
        lines.append("")
        lines.append('\t\tannotation UnderlyingDateTimeDataType = Date')
    return "\n".join(lines) + "\n"


def tmdl_partition(table, steps, last):
    body = ["\t\t\t\tlet"]
    for i, s in enumerate(steps):
        body.append("\t\t\t\t    " + s + ("," if i < len(steps) - 1 else ""))
    body += ["\t\t\t\tin", f"\t\t\t\t    {last}"]
    return (f"\tpartition {q(table)} = m\n\t\tmode: import\n\t\tsource =\n" + "\n".join(body) + "\n")


def tmdl_table(name, cols, steps, last, extra="", data_category=None, key_col=None):
    out = [f"table {q(name)}", f"\tlineageTag: {uid()}"]
    if data_category:
        out.append(f"\tdataCategory: {data_category}")
    out.append("")
    if extra:
        out.append(extra)
    for c, t in cols:
        out.append(tmdl_column(name, c, t, key=(c == key_col)))
    out.append(tmdl_partition(name, steps, last))
    out.append("\tannotation PBI_ResultType = Table\n")
    return "\n".join(out)


def tmdl_measures():
    out = []
    for name, folder, fmt, dax in MEASURES:
        if "\n" in dax:
            out.append(f"\tmeasure {q(name)} =")
            out += ["\t\t\t" + line for line in dax.split("\n")]
        else:
            out.append(f"\tmeasure {q(name)} = {dax}")
        if fmt:
            out.append(f"\t\tformatString: {fmt}")
        out.append(f"\t\tdisplayFolder: {folder}")
        out.append(f"\t\tlineageTag: {uid()}")
        out.append("")
    return "\n".join(out)


def build_model():
    d = SM / "definition"
    write_json(SM / "definition.pbism", {
        "$schema": SCHEMA + "item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    order = ["DataFolder", "Sales", "Products", "Customers", "Stores", "Returns", "Targets", "Date",
             "Regions", "_Measures"]
    write(d / "model.tmdl", (
        "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
        f"\tannotation PBI_QueryOrder = {json.dumps(order)}\n\n"
        "\tannotation __PBI_TimeIntelligenceEnabled = 0\n"))
    folder = str(DATA) + "\\"
    write(d / "expressions.tmdl", (
        f'expression DataFolder = "{folder}" meta [IsParameterQuery = true, Type = "Text", '
        f"IsParameterQueryRequired = true]\n\tlineageTag: {uid()}\n\n\tannotation PBI_ResultType = Text\n"))

    tables = d / "tables"
    for name, cols in CSV_TABLES.items():
        steps, last = csv_query(name, cols)
        all_cols = cols + EXTRA_STEPS.get(name, ([], []))[1]
        write(tables / f"{name}.tmdl", tmdl_table(name, all_cols, steps, last))
    write(tables / "Date.tmdl", tmdl_table("Date", DATE_COLS, DATE_STEPS, DATE_STEPS[-1].split(" = ")[0],
                                           data_category="Time", key_col="Date"))
    write(tables / "Regions.tmdl", tmdl_table(
        "Regions", [("Region", S)],
        ['Source = Table.Distinct(Table.SelectColumns(Stores, {"Region"}))'], "Source"))
    # Measures table: one hidden column, all measures
    mt = [f"table _Measures", f"\tlineageTag: {uid()}", "", tmdl_measures(),
          "\tcolumn Column", "\t\tdataType: string", "\t\tisHidden", f"\t\tlineageTag: {uid()}",
          "\t\tsummarizeBy: none", "\t\tsourceColumn: Column", "", "\t\tannotation SummarizationSetBy = Automatic", "",
          tmdl_partition("_Measures", ['Source = #table(type table [Column = text], {})'], "Source"),
          "\tannotation PBI_ResultType = Table", ""]
    write(tables / "_Measures.tmdl", "\n".join(mt))

    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        rel.append(f"relationship {uid()}\n\tfromColumn: {q(ft)}.{q(fc)}\n\ttoColumn: {q(tt)}.{q(tc)}\n")
    write(d / "relationships.tmdl", "\n".join(rel))


# =====================================================================================
# REPORT
# =====================================================================================
RD = SCHEMA + "item/report/definition/"
VC_SCHEMA = RD + "visualContainer/2.1.0/schema.json"
W, H = 1280, 720


def lit(v):
    if isinstance(v, bool):
        return {"expr": {"Literal": {"Value": "true" if v else "false"}}}
    if isinstance(v, (int, float)):
        return {"expr": {"Literal": {"Value": f"{v}D"}}}
    return {"expr": {"Literal": {"Value": "'" + str(v).replace("'", "''") + "'"}}}


def col(entity, prop):
    return ("Column", entity, prop)


def m(prop):
    return ("Measure", "_Measures", prop)


def field_json(f):
    kind, entity, prop = f
    return {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def projection(f):
    _, entity, prop = f
    return {"field": field_json(f), "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop, "active": True} \
        if f[0] == "Column" else {"field": field_json(f), "queryRef": f"{entity}.{prop}", "nativeQueryRef": prop}


class Page:
    def __init__(self, name, display):
        self.name, self.display, self.visuals = name, display, []

    def add(self, vtype, box, roles=None, title=None, sort=None, objects=None, sync=None, container=None):
        x, y, w, h = box
        v = {"visualType": vtype}
        if roles:
            qs = {role: {"projections": [projection(f) for f in fields]} for role, fields in roles.items()}
            v["query"] = {"queryState": qs}
            if sort:
                f, direction = sort
                v["query"]["sortDefinition"] = {
                    "sort": [{"field": field_json(f), "direction": direction}], "isDefaultSort": False}
        if objects:
            v["objects"] = objects
        vco = dict(container or {})
        if title:
            vco["title"] = [{"properties": {"show": lit(True), "text": lit(title)}}]
        elif vtype in ("card", "slicer", "textbox"):
            vco["title"] = [{"properties": {"show": lit(False)}}]
        if vco:
            v["visualContainerObjects"] = vco
        if sync:
            v["syncGroup"] = {"groupName": sync, "fieldChanges": True, "filterChanges": True}
        v["drillFilterOtherVisuals"] = True
        name = f"{self.name}_{len(self.visuals) + 1:02d}"
        self.visuals.append({
            "$schema": VC_SCHEMA, "name": name,
            "position": {"x": x, "y": y, "z": len(self.visuals) * 1000, "width": w, "height": h,
                         "tabOrder": len(self.visuals) * 1000},
            "visual": v})

    # ---------- reusable pieces
    def header(self, subtitle):
        self.add("textbox", (16, 10, 430, 60), objects={"general": [{"properties": {"paragraphs": [
            {"textRuns": [{"value": "Retail Sales Dashboard",
                           "textStyle": {"fontWeight": "bold", "fontSize": "18pt", "color": "#191919"}}]},
            {"textRuns": [{"value": subtitle, "textStyle": {"fontSize": "11pt", "color": "#666666"}}]},
        ]}}]})
        slicers = [("Year", col("Date", "Year")), ("Channel", col("Sales", "Channel")),
                   ("Region", col("Regions", "Region")), ("Category", col("Products", "Category"))]
        for i, (label, f) in enumerate(slicers):
            self.add("slicer", (464 + i * 202, 12, 190, 58), roles={"Values": [f]}, sync=label,
                     objects={"data": [{"properties": {"mode": lit("Dropdown")}}]})

    def cards(self, measures, y=82, h=92):
        n = len(measures)
        w = (W - 32 - (n - 1) * 12) / n
        for i, ms in enumerate(measures):
            self.add("card", (round(16 + i * (w + 12)), y, round(w), h), roles={"Values": [m(ms)]})


def build_pages():
    pages = []
    ym = col("Date", "Year-Month")

    p = Page("overview", "Executive Overview")
    p.header("Overview · 2024–2025")
    p.cards(["Total Sales", "Total Profit", "Profit Margin %", "Orders", "Avg Order Value", "Sales YoY %"])
    p.add("lineChart", (16, 186, 812, 256), {"Category": [ym], "Y": [m("Total Sales"), m("Sales LY")]},
          title="Monthly sales vs same month last year", sort=(ym, "Ascending"))
    p.add("textbox", (840, 186, 424, 256), objects={"general": [{"properties": {"paragraphs": [
        {"textRuns": [{"value": "Key findings", "textStyle": {"fontWeight": "bold", "fontSize": "12pt"}}]},
        {"textRuns": [{"value": "• Sales grew 9.7% in 2025; Nov–Dec bring 23% of yearly revenue."}]},
        {"textRuns": [{"value": "• Online share rose from 35% to 48% of sales."}]},
        {"textRuns": [{"value": "• Furniture is #2 by sales but earns only a 1.4% margin."}]},
        {"textRuns": [{"value": "• Lines discounted over 20% lose money 42% of the time."}]},
        {"textRuns": [{"value": "• South reached ~87% of its 2025 target; West ~118%."}]},
    ]}}]})
    cat = col("Products", "Category")
    p.add("clusteredBarChart", (16, 454, 404, 252), {"Category": [cat], "Y": [m("Total Sales"), m("Total Profit")]},
          title="Sales and profit by category", sort=(m("Total Sales"), "Descending"))
    p.add("clusteredColumnChart", (432, 454, 404, 252), {"Category": [cat], "Y": [m("Profit Margin %")]},
          title="Profit margin by category", sort=(m("Profit Margin %"), "Descending"))
    reg = col("Regions", "Region")
    p.add("clusteredBarChart", (848, 454, 416, 252), {"Category": [reg], "Y": [m("Total Sales"), m("Target Sales")]},
          title="Sales vs target by region", sort=(m("Total Sales"), "Descending"))
    pages.append(p)

    p = Page("products", "Products & Discounts")
    p.header("Products & discounts")
    p.add("pivotTable", (16, 82, 620, 624),
          {"Rows": [cat, col("Products", "SubCategory"), col("Products", "ProductName")],
           "Values": [m("Total Sales"), m("Total Profit"), m("Profit Margin %"), m("Return Rate %")]},
          title="Category → sub-category → product")
    p.add("scatterChart", (648, 82, 616, 300),
          {"Category": [col("Products", "SubCategory")], "Series": [cat],
           "X": [m("Total Sales")], "Y": [m("Profit Margin %")]},
          title="Sales vs profit margin by sub-category")
    p.add("clusteredBarChart", (648, 394, 304, 312),
          {"Category": [col("Products", "ProductName")], "Y": [m("Top 10 Product Sales")]},
          title="Top 10 products by sales", sort=(m("Top 10 Product Sales"), "Descending"))
    band = col("Sales", "Discount Band")
    p.add("clusteredColumnChart", (964, 394, 300, 312), {"Category": [band], "Y": [m("Loss-Making Lines %")]},
          title="Loss-making lines by discount band", sort=(band, "Ascending"))
    pages.append(p)

    p = Page("customers", "Customers")
    p.header("Customers")
    p.cards(["Active Customers", "Repeat Customer %", "Sales per Customer", "Avg Order Value"])
    seg = col("Customers", "Segment")
    p.add("clusteredBarChart", (16, 186, 400, 256), {"Category": [seg], "Y": [m("Total Sales")]},
          title="Sales by customer segment", sort=(m("Total Sales"), "Descending"))
    age = col("Customers", "AgeGroup")
    p.add("clusteredColumnChart", (428, 186, 400, 256), {"Category": [age], "Y": [m("Total Sales")]},
          title="Sales by age group", sort=(age, "Ascending"))
    p.add("lineChart", (840, 186, 424, 256), {"Category": [ym], "Y": [m("Active Customers")]},
          title="Active customers per month", sort=(ym, "Ascending"))
    p.add("tableEx", (16, 454, 812, 252),
          {"Values": [col("Customers", "CustomerID"), col("Customers", "CustomerName"), seg,
                      col("Customers", "Region"), m("Top 20 Customer Orders"), m("Top 20 Customer Sales")]},
          title="Top 20 customers by sales", sort=(m("Top 20 Customer Sales"), "Descending"))
    p.add("clusteredBarChart", (840, 454, 424, 252), {"Category": [seg], "Y": [m("Avg Order Value")]},
          title="Average order value by segment", sort=(m("Avg Order Value"), "Descending"))
    pages.append(p)

    p = Page("regions", "Regions & Channels")
    p.header("Regions & channels")
    p.add("tableEx", (16, 82, 620, 300),
          {"Values": [reg, m("Total Sales"), m("Target Sales"), m("Variance to Target"),
                      m("Target Attainment %"), m("Target Status")]},
          title="Target attainment by region", sort=(m("Target Attainment %"), "Descending"))
    p.add("clusteredBarChart", (648, 82, 616, 300),
          {"Category": [col("Stores", "StoreName")], "Y": [m("Total Sales")]},
          title="Sales by store", sort=(m("Total Sales"), "Descending"))
    p.add("lineChart", (16, 394, 620, 312), {"Category": [ym], "Y": [m("Online Share %")]},
          title="Online share of sales by month", sort=(ym, "Ascending"))
    p.add("columnChart", (648, 394, 616, 312),
          {"Category": [ym], "Series": [col("Sales", "Channel")], "Y": [m("Total Sales")]},
          title="Monthly sales by channel", sort=(ym, "Ascending"))
    pages.append(p)

    p = Page("returns", "Returns")
    p.header("Returns")
    p.cards(["Returned Lines", "Return Rate %", "Refund Amount", "Net Sales After Returns"])
    p.add("clusteredBarChart", (16, 186, 404, 256), {"Category": [cat], "Y": [m("Return Rate %")]},
          title="Return rate by category", sort=(m("Return Rate %"), "Descending"))
    reason = col("Returns", "ReturnReason")
    p.add("clusteredBarChart", (432, 186, 404, 256), {"Category": [reason], "Y": [m("Returned Lines")]},
          title="Returned lines by reason", sort=(m("Returned Lines"), "Descending"))
    p.add("clusteredBarChart", (848, 186, 416, 256), {"Category": [col("Sales", "Channel")], "Y": [m("Return Rate %")]},
          title="Return rate by channel", sort=(m("Return Rate %"), "Descending"))
    p.add("lineChart", (16, 454, 620, 252), {"Category": [ym], "Y": [m("Return Rate %")]},
          title="Return rate by month", sort=(ym, "Ascending"))
    p.add("clusteredBarChart", (648, 454, 616, 252), {"Category": [cat], "Y": [m("Refund Amount")]},
          title="Refunds by category", sort=(m("Refund Amount"), "Descending"))
    pages.append(p)
    return pages


def build_report():
    write_json(RP / "definition.pbir", {
        "$schema": SCHEMA + "item/report/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    d = RP / "definition"
    write_json(d / "version.json", {"$schema": RD + "versionMetadata/1.0.0/schema.json", "version": "2.0.0"})
    write_json(d / "report.json", {
        "$schema": RD + "report/2.1.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": BASE_THEME, "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "SalesTheme.json", "reportVersionAtImport": "5.61", "type": "RegisteredResources"}},
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": BASE_THEME, "path": f"BaseThemes/{BASE_THEME}.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SalesTheme.json", "path": "SalesTheme.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "defaultDrillFilterOtherVisuals": True,
                     "allowChangeFilterTypes": True, "useEnhancedTooltips": True,
                     "useDefaultAggregateDisplayName": True}})
    sr = RP / "StaticResources"
    (sr / "SharedResources" / "BaseThemes").mkdir(parents=True, exist_ok=True)
    shutil.copy(BASE_THEME_DIR / f"{BASE_THEME}.JSON", sr / "SharedResources" / "BaseThemes" / f"{BASE_THEME}.json")
    (sr / "RegisteredResources").mkdir(parents=True, exist_ok=True)
    shutil.copy(OUT / "SalesTheme.json", sr / "RegisteredResources" / "SalesTheme.json")

    pages = build_pages()
    write_json(d / "pages" / "pages.json", {"$schema": RD + "pagesMetadata/1.0.0/schema.json",
                                            "pageOrder": [p.name for p in pages], "activePageName": pages[0].name})
    for p in pages:
        pd = d / "pages" / p.name
        write_json(pd / "page.json", {"$schema": RD + "page/2.0.0/schema.json", "name": p.name,
                                      "displayName": p.display, "displayOption": "FitToPage",
                                      "height": H, "width": W})
        for v in p.visuals:
            write_json(pd / "visuals" / v["name"] / "visual.json", v)
    return pages


if __name__ == "__main__":
    for folder in (SM, RP):
        if folder.exists():
            shutil.rmtree(folder)
    build_model()
    pages = build_report()
    write_json(OUT / f"{NAME}.pbip", {
        "$schema": SCHEMA + "pbip/pbipProperties/1.0.0/schema.json", "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}], "settings": {"enableAutoRecovery": True}})
    print(f"Built {OUT / (NAME + '.pbip')}: {len(MEASURES)} measures, {len(pages)} pages, "
          f"{sum(len(p.visuals) for p in pages)} visuals")
