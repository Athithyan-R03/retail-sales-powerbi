# DAX for the Retail Sales dashboard

Copy each block into Power BI Desktop. **New table** blocks go under *Modeling → New table*.
**New column** blocks: select the table first, then *Modeling → New column*. **Measures**:
select the `_Measures` table (see step 1), then *Modeling → New measure*, and paste one measure at a time.

---

## 1. Helper tables (Modeling → New table)

```dax
_Measures = { BLANK() }
```
> An empty table that holds all the measures. After you add the first measure, hide its `Value` column.

```dax
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2024, 1, 1 ), DATE ( 2025, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Quarter", "Q" & QUARTER ( [Date] ),
    "Month Number", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "MMM" ),
    "Year-Month", FORMAT ( [Date], "YYYY-MM" ),
    "Month Start", DATE ( YEAR ( [Date] ), MONTH ( [Date] ), 1 ),
    "Weekday", FORMAT ( [Date], "ddd" ),
    "Weekday Number", WEEKDAY ( [Date], 2 )
)
```
> Then: *Table tools → Mark as date table* (column `Date`). Select `Month` → *Sort by column* → `Month Number`.
> Select `Weekday` → *Sort by column* → `Weekday Number`.

```dax
Regions = DISTINCT ( Stores[Region] )
```
> Shared region dimension, so sales (by store) and targets (by region) can be compared.

---

## 2. Calculated columns

**Sales table**
```dax
Discount Band =
SWITCH (
    TRUE (),
    Sales[DiscountPct] = 0, "0%",
    Sales[DiscountPct] <= 0.10, "1–10%",
    Sales[DiscountPct] <= 0.20, "11–20%",
    "Over 20%"
)
```
```dax
Discount Band Order =
SWITCH ( Sales[Discount Band], "0%", 1, "1–10%", 2, "11–20%", 3, 4 )
```
> Sort `Discount Band` by `Discount Band Order`.

```dax
Days to Ship = DATEDIFF ( Sales[OrderDate], Sales[ShipDate], DAY )
```
```dax
Is Returned = IF ( COUNTROWS ( RELATEDTABLE ( Returns ) ) > 0, "Returned", "Kept" )
```

---

## 3. Measures (on `_Measures`)

### Core
```dax
Total Sales = SUM ( Sales[SalesAmount] )
```
```dax
Total Cost = SUM ( Sales[CostAmount] )
```
```dax
Total Profit = SUM ( Sales[Profit] )
```
```dax
Profit Margin % = DIVIDE ( [Total Profit], [Total Sales] )
```
```dax
Orders = DISTINCTCOUNT ( Sales[OrderID] )
```
```dax
Units Sold = SUM ( Sales[Quantity] )
```
```dax
Avg Order Value = DIVIDE ( [Total Sales], [Orders] )
```
```dax
Active Customers = DISTINCTCOUNT ( Sales[CustomerID] )
```

### Discounts
```dax
Discount Amount = SUM ( Sales[GrossAmount] ) - SUM ( Sales[SalesAmount] )
```
```dax
Effective Discount % = DIVIDE ( [Discount Amount], SUM ( Sales[GrossAmount] ) )
```
```dax
Loss-Making Lines % =
DIVIDE (
    COUNTROWS ( FILTER ( Sales, Sales[Profit] < 0 ) ),
    COUNTROWS ( Sales )
)
```

### Time intelligence
```dax
Sales LY = CALCULATE ( [Total Sales], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```
```dax
Sales YoY % =
IF (
    HASONEVALUE ( 'Date'[Year] ),
    DIVIDE ( [Total Sales] - [Sales LY], [Sales LY] )
)
```
```dax
Profit LY = CALCULATE ( [Total Profit], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )
```
```dax
Profit YoY % =
IF (
    HASONEVALUE ( 'Date'[Year] ),
    DIVIDE ( [Total Profit] - [Profit LY], [Profit LY] )
)
```
> Blank unless one year is in view (a Year slicer selection, or a month on a chart axis); otherwise two years would be compared with one.

```dax
Sales YTD = TOTALYTD ( [Total Sales], 'Date'[Date] )
```
```dax
Sales Rolling 3M =
CALCULATE (
    [Total Sales],
    DATESINPERIOD ( 'Date'[Date], MAX ( 'Date'[Date] ), -3, MONTH )
)
```

### Targets
```dax
Target Sales = SUM ( Targets[TargetSales] )
```
```dax
Variance to Target = [Total Sales] - [Target Sales]
```
```dax
Target Attainment % = DIVIDE ( [Total Sales], [Target Sales] )
```
```dax
Target Status =
VAR a = [Target Attainment %]
RETURN
    SWITCH ( TRUE (), ISBLANK ( a ), BLANK (), a >= 1, "On target", a >= 0.9, "Near target", "Below target" )
```

### Channel
```dax
Online Sales = CALCULATE ( [Total Sales], Sales[Channel] = "Online" )
```
```dax
Online Share % =
DIVIDE ( [Online Sales], CALCULATE ( [Total Sales], REMOVEFILTERS ( Sales[Channel] ) ) )
```

### Customers
```dax
New Customers =
VAR PeriodStart = MIN ( 'Date'[Date] )
VAR PeriodEnd = MAX ( 'Date'[Date] )
RETURN
    COUNTROWS (
        FILTER (
            VALUES ( Sales[CustomerID] ),
            VAR FirstPurchase =
                CALCULATE ( MIN ( Sales[OrderDate] ), REMOVEFILTERS ( 'Date' ) )
            RETURN FirstPurchase >= PeriodStart && FirstPurchase <= PeriodEnd
        )
    )
```
> "New" means the customer's first purchase falls in the selected period. Since the data starts in
> January 2024, almost everyone counts as new in early 2024: read this trend from 2025 on.

```dax
Repeat Customers =
COUNTROWS (
    FILTER ( VALUES ( Sales[CustomerID] ), CALCULATE ( DISTINCTCOUNT ( Sales[OrderID] ) ) > 1 )
)
```
```dax
Repeat Customer % = DIVIDE ( [Repeat Customers], [Active Customers] )
```
```dax
Sales per Customer = DIVIDE ( [Total Sales], [Active Customers] )
```

### Returns
```dax
Returned Lines = COUNTROWS ( Returns )
```
```dax
Return Rate % = DIVIDE ( [Returned Lines], COUNTROWS ( Sales ) )
```
```dax
Refund Amount = SUM ( Returns[RefundAmount] )
```
```dax
Net Sales After Returns = [Total Sales] - [Refund Amount]
```

### Ranking
```dax
Product Sales Rank =
RANKX ( ALLSELECTED ( Products[ProductName] ), [Total Sales], , DESC, DENSE )
```

---

## 4. Formatting the measures

Select each measure and set its format in *Measure tools*:

| Format | Measures |
|---|---|
| Currency, 0 decimals | Total Sales, Total Cost, Total Profit, Sales LY, Profit LY, Sales YTD, Sales Rolling 3M, Target Sales, Variance to Target, Online Sales, Discount Amount, Refund Amount, Net Sales After Returns, Sales per Customer |
| Currency, 2 decimals | Avg Order Value |
| Percentage, 1 decimal | every measure ending in `%` |
| Whole number | Orders, Units Sold, Active Customers, New Customers, Repeat Customers, Returned Lines, Product Sales Rank |

Use *Display folders* (Model view → Properties) named Core, Discounts, Time, Targets, Channel, Customers and Returns to keep the field list tidy.
