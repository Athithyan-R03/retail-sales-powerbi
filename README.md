# Retail Sales Analytics: Power BI Dashboard

A complete data analytics project: a two-year retail sales dataset (2024–2025, 66k order lines),
a star-schema data model, 36 DAX measures, and a 5-page Power BI report that answers real business questions.

> **About the data:** it is synthetic. `generate_data.py` simulates 14 stores (13 physical plus
> online), 88 products, 4,000 customers, returns and monthly targets, with realistic patterns
> built in. It is safe to publish in a portfolio. Re-running the script produces the same data
> (fixed random seed).

![Web version of the retail sales dashboard](docs/web-dashboard.png)

*Web version of the dashboard, with filters for year, region and category. To try it, download the repo and open
`website/index.html` in a browser.*

## Highlights

- Built a **5-page interactive Power BI report** (62 visuals) covering sales trends, product profitability,
  discounts, regional targets, customers and returns.
- Designed a **star-schema data model** over 66,000+ order lines and wrote **36 DAX measures**, including
  year-over-year growth and profit margin.
- Wrote **Python scripts** to generate the synthetic dataset and to build the Power BI project from code.

**What the data shows:**

- Sales grew **9.7%** in 2025, reaching 35.4 M over two years.
- Furniture is the #2 category by revenue but has only a **1.4%** profit margin.
- **42%** of lines discounted more than 20% lose money, compared with 4% of lines with smaller discounts.

**Tools:** Power BI · DAX · Power Query · Python

## Project files

| File | What it is |
|---|---|
| `generate_data.py` | Creates the dataset (Python standard library only, takes ~15 s) |
| `data/Sales.csv` | Fact table: one row per order line (66,357 rows) |
| `data/Products.csv` · `Customers.csv` · `Stores.csv` | Dimension tables |
| `data/Returns.csv` | Returned order lines with reason and refund amount |
| `data/Targets.csv` | Monthly sales target per region |
| `website/` | Interactive web version of the dashboard (HTML and JavaScript) |
| `build_web.py` | Summarises the CSVs into `website/data.js` for the web version |
| `powerbi/DAX.md` | Every calculated table, column and measure, ready to paste |
| `powerbi/SalesTheme.json` | Colour theme (colour-blind-safe palette) |

## Quick start: open the ready-made report

`build_pbip.py` generates a complete Power BI Project: data model, measures and all 5 pages.

1. In Power BI Desktop: *File → Options and settings → Options → Preview features*, turn on
   **Power BI Project (.pbip) save option**, **Store semantic model using TMDL format** and
   **Store reports using enhanced metadata format (PBIR)**, then restart Desktop.
2. Open `powerbi/SalesDashboard.pbip`.
3. Click **Home → Refresh** to load the CSVs. The project stores no data, only the queries that read it.
4. If you moved the project folder: *Transform data → Edit parameters → DataFolder*, set the new path to
   the `data` folder, ending with `\`. Then refresh again.

To change the report in code, edit `build_pbip.py` and run `python build_pbip.py`. Close the report in Desktop first, because this overwrites the
`SalesDashboard.SemanticModel` and `SalesDashboard.Report` folders. If you edit in Desktop instead, *Save* writes
your changes back to the same folders.

The manual build guide below is still useful if you want to learn how to build the report yourself.

| File | What it is |
|---|---|
| `build_pbip.py` | Generates the Power BI Project |
| `powerbi/SalesDashboard.pbip` | Open this in Power BI Desktop |
| `powerbi/SalesDashboard.SemanticModel/` | Model as TMDL: Power Query, relationships, 36 measures |
| `powerbi/SalesDashboard.Report/` | Report as PBIR: 5 pages, 62 visuals |

## Business questions the dashboard answers

1. How are revenue and profit trending, and are we growing year over year?
2. Which categories and products make money, and which only make revenue?
3. Are discounts helping or hurting?
4. Which regions are hitting their targets?
5. How fast is online growing compared with stores?
6. Who are our customers, and how concentrated is revenue?
7. What is being returned, and why?

---

## Build it: step by step

### Step 1: Load the data
1. Open **Power BI Desktop** → *Home → Get data → Text/CSV*.
2. Load all six CSVs from the `data` folder (load each one, or use *Get data → Folder* and
   combine). In **Transform data** (Power Query), check the column types:
   - Dates (`OrderDate`, `ShipDate`, `ReturnDate`, `SignupDate`, `OpenDate`, `MonthStart`) → **Date**
   - Money (`UnitPrice`, `GrossAmount`, `SalesAmount`, `CostAmount`, `Profit`, `ListPrice`, `UnitCost`, `RefundAmount`, `TargetSales`) → **Fixed decimal number**
   - `DiscountPct` → **Decimal number**, `Quantity` → **Whole number**
3. *Close & Apply*.

### Step 2: Apply the theme
*View → Themes → Browse for themes* → pick `powerbi/SalesTheme.json`.

### Step 3: Create the helper tables
From `powerbi/DAX.md` section 1, create `_Measures`, `Date` and `Regions`.
Mark `Date` as the date table.

### Step 4: Build the model (Model view)
Create these relationships, all **one-to-many with single-direction filtering**. Delete any
relationships Power BI created automatically that are not in this list.

```
Date[Date]            1 ──► *  Sales[OrderDate]
Products[ProductID]   1 ──► *  Sales[ProductID]
Customers[CustomerID] 1 ──► *  Sales[CustomerID]
Stores[StoreID]       1 ──► *  Sales[StoreID]
Sales[OrderLineID]    1 ──► *  Returns[OrderLineID]
Regions[Region]       1 ──► *  Stores[Region]
Regions[Region]       1 ──► *  Targets[Region]
Date[Date]            1 ──► *  Targets[MonthStart]
```

```
                 ┌──────────┐
                 │   Date   │──────────────┐
                 └────┬─────┘              │
┌──────────┐     ┌────▼─────┐     ┌────────▼──┐
│ Products │────►│  SALES   │     │  Targets  │
└──────────┘     │  (fact)  │     └────────▲──┘
┌──────────┐     │          │     ┌────────┴──┐
│Customers │────►│          │◄────│  Stores   │◄── Regions
└──────────┘     └────┬─────┘     └───────────┘      │
                      ▼                              │
                 ┌──────────┐            (Regions also filters Targets)
                 │ Returns  │
                 └──────────┘
```

Hide the foreign-key columns in `Sales` (ProductID, CustomerID, StoreID). Report users should
use the dimension columns. **When comparing with targets, always use `Regions[Region]`,
not `Stores[Region]`.**

### Step 5: Add calculated columns and measures
Paste everything in `powerbi/DAX.md` sections 2–3, then format the measures as in section 4.

### Step 6: Build the pages

Use a 1280×720 canvas. Put the slicers in one row across the top of every page:
**Year** (`Date[Year]`), **Channel**, **Region** (`Regions[Region]`) and **Category**. Sync them across pages
(*View → Sync slicers*).

#### Page 1: Executive Overview
| Visual | Fields |
|---|---|
| 6 KPI **cards** in a row | Total Sales, Total Profit, Profit Margin %, Orders, Avg Order Value, Sales YoY % |
| **Line chart**: "Monthly sales, this year vs last year" | X: `Date[Year-Month]` · Y: Total Sales, Sales LY |
| **Clustered bar**: "Sales and profit by category" | Y: `Products[Category]` · X: Total Sales, Total Profit |
| **Clustered bar**: "Sales vs target by region" | Y: `Regions[Region]` · X: Total Sales, Target Sales |
| **Card** or text box | 3 key findings (see below) |

#### Page 2: Products & Discounts
| Visual | Fields |
|---|---|
| **Matrix** | Rows: Category → SubCategory → ProductName · Values: Total Sales, Total Profit, Profit Margin %, Return Rate % · conditional formatting (background, diverging) on Profit Margin % |
| **Scatter**: "Sales vs margin by sub-category" | Values: SubCategory · X: Total Sales · Y: Profit Margin % · Legend: Category |
| **Bar**: "Top 10 products by sales" | Y: ProductName · X: Total Sales · filter pane: *Top N = 10 by Total Sales* |
| **Column**: "Share of loss-making lines by discount band" | X: `Sales[Discount Band]` · Y: Loss-Making Lines % |

#### Page 3: Customers
| Visual | Fields |
|---|---|
| Cards | Active Customers, New Customers, Repeat Customer %, Sales per Customer |
| **Bar**: "Sales by segment" | `Customers[Segment]` · Total Sales |
| **Column**: "Sales by age group" | `Customers[AgeGroup]` · Total Sales |
| **Line**: "New customers per month" | `Date[Year-Month]` · New Customers |
| **Table**: "Top 20 customers" | CustomerName, Segment, Orders, Total Sales, Total Profit · Top N 20 |

#### Page 4: Regions & Channels
| Visual | Fields |
|---|---|
| **Map** (bubble) | Location: `Stores[City]` · Size: Total Sales · Tooltips: Target Attainment % |
| **Table**: "Target attainment by region" | Regions[Region], Total Sales, Target Sales, Variance to Target, Target Attainment % · conditional formatting *icons* on attainment (≥100% green ✓, 90–100% amber !, <90% red ✕) |
| **Line**: "Online share of sales by month" | `Date[Year-Month]` · Online Share % |
| **Stacked column**: "Monthly sales by channel" | `Date[Year-Month]` · Total Sales · Legend: Channel |

#### Page 5: Returns
| Visual | Fields |
|---|---|
| Cards | Returned Lines, Return Rate %, Refund Amount, Net Sales After Returns |
| **Bar**: "Return rate by category" | Category · Return Rate % |
| **Bar**: "Returns by reason" | `Returns[ReturnReason]` · Returned Lines |
| **Clustered bar**: "Return rate by channel" | Channel · Return Rate % |

### Step 7: Finishing touches
- Add a **drill-through** page "Product detail" with ProductName as the drill-through field.
- Give each chart a title that says what it shows (e.g. "Monthly sales, 2025 vs 2024").
- Add **tooltips** pages or field tooltips (Profit Margin %, Orders) to the bar charts.
- Use bookmarks and buttons for page navigation on the left edge.
- Never put two measures with different scales on a second Y-axis. Use two charts instead.

---

## Key findings (what the dashboard should show)

These are the answers you should find once the report is built. Use them to check your measures.

| Metric (2024–2025 total) | Value |
|---|---|
| Total sales | 35.4 M |
| Total profit | 5.03 M (14.2% margin) |
| Orders | 33,393 (avg order value ~1,060) |
| Sales growth 2025 vs 2024 | +9.7% |

1. **Growth is steady and seasonal.** Sales grew 9.7% year over year. November and December
   alone bring 23% of annual revenue, so stock and staff planning should centre on Q4.
2. **Online is taking over.** Online share of sales rose from **35% in 2024 to 48% in 2025**.
   Online also has a higher return rate (late deliveries are a return reason that hardly exists in stores).
3. **Furniture sells but doesn't earn.** It is the #2 category by revenue (11.9 M) but has
   only a **1.4% margin**. When a Furniture line is discounted more than 20%, it loses on average
   **29%** of its sales value. Accessories earn the best margin (~44%).
4. **Deep discounts destroy profit.** Lines discounted more than 20% are loss-making **42%** of the
   time, compared with 4% for lines with smaller discounts. *Recommendation:* cap discounts at
   20%, especially on Furniture and Electronics.
5. **The South is the problem region.** In 2025 the West (118%), Online (115%), East (110%) and
   Central (109%) beat target; the **South reached only ~87%**.
6. **Electronics has the most returns** (~10.5% of lines). "Defective" and "Changed mind" are the
   top reasons, so working on supplier quality and product descriptions would help.
7. **Revenue is concentrated.** The top 10% of customers bring in **~46% of revenue**, which
   makes a loyalty programme for them worthwhile.

## Skills this project demonstrates
Data modelling (star schema, shared dimensions for targets at a different grain) · DAX
(time intelligence, context transition, ranking, customer cohorts) · Power Query data typing ·
dashboard design (KPI hierarchy, consistent colour-blind-safe theme, conditional formatting) ·
turning analysis into business recommendations.
