"""
Generates a realistic retail sales dataset (star schema) for a Power BI dashboard.

Output (in ./data):
  Sales.csv      - fact table, one row per order line (2024-01-01 .. 2025-12-31)
  Products.csv   - product dimension
  Customers.csv  - customer dimension
  Stores.csv     - store / region dimension
  Returns.csv    - returned order lines
  Targets.csv    - monthly revenue targets per region

Built-in patterns to discover in the dashboard:
  * ~10% year-over-year revenue growth, with Q4 (Nov/Dec) holiday peaks
  * Online share rising from ~35% to ~48% of revenue
  * Furniture has high revenue but near-zero margin; Accessories the best margin
  * Discounts above 20% push ~40% of order lines into a loss
  * 2025: West and Online beat target, the South misses it badly
  * Electronics has the highest return rate

Run:  python generate_data.py
Uses only the Python standard library; the seed makes the output reproducible.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path

random.seed(42)
OUT = Path(__file__).parent / "data"
OUT.mkdir(exist_ok=True)

START, END = date(2024, 1, 1), date(2025, 12, 31)

# ---------------------------------------------------------------- Stores
STORES = [
    # StoreID, StoreName, City, State, Region, OpenDate, StoreType
    ("S01", "Seattle Downtown", "Seattle", "Washington", "West", "2018-03-01", "Flagship"),
    ("S02", "San Francisco Bay", "San Francisco", "California", "West", "2017-06-15", "Flagship"),
    ("S03", "Los Angeles Grove", "Los Angeles", "California", "West", "2019-09-01", "Standard"),
    ("S04", "Denver Central", "Denver", "Colorado", "West", "2021-04-10", "Standard"),
    ("S05", "Chicago Loop", "Chicago", "Illinois", "Central", "2016-11-20", "Flagship"),
    ("S06", "Dallas North", "Dallas", "Texas", "Central", "2020-02-01", "Standard"),
    ("S07", "Minneapolis Mall", "Minneapolis", "Minnesota", "Central", "2022-08-15", "Outlet"),
    ("S08", "New York Fifth Ave", "New York", "New York", "East", "2015-05-01", "Flagship"),
    ("S09", "Boston Back Bay", "Boston", "Massachusetts", "East", "2019-01-12", "Standard"),
    ("S10", "Philadelphia Center", "Philadelphia", "Pennsylvania", "East", "2021-10-01", "Outlet"),
    ("S11", "Atlanta Midtown", "Atlanta", "Georgia", "South", "2018-07-07", "Standard"),
    ("S12", "Miami Beach", "Miami", "Florida", "South", "2020-12-01", "Standard"),
    ("S13", "Houston Galleria", "Houston", "Texas", "South", "2023-03-15", "Outlet"),
    ("ONL", "Online Store", "Online", "Online", "Online", "2015-01-01", "Online"),
]
PHYSICAL = [s for s in STORES if s[0] != "ONL"]
REGION_WEIGHT = {"West": 1.25, "Central": 1.0, "East": 1.15, "South": 0.85}

# ---------------------------------------------------------------- Products
# Category: (subcategories, price range, margin range, return rate)
CATALOG = {
    "Electronics": (
        {"Laptops": ["Pro 14", "Air 13", "Gaming 16", "Business 15"],
         "Phones": ["Pixel X", "Nova 5G", "Edge Plus", "Lite S"],
         "Audio": ["Studio Headphones", "Buds Pro", "Soundbar 300", "Party Speaker"],
         "Tablets": ["Tab 11", "Tab Mini", "Tab Pro 12"]},
        (80, 1800), (0.18, 0.30), 0.09),
    "Furniture": (
        {"Chairs": ["Ergo Chair", "Lounge Chair", "Dining Chair Set", "Gaming Chair"],
         "Tables": ["Oak Desk", "Standing Desk", "Coffee Table", "Dining Table"],
         "Storage": ["Bookcase 5-Shelf", "File Cabinet", "Wardrobe"]},
        (60, 1400), (0.06, 0.16), 0.05),
    "Office Supplies": (
        {"Paper": ["Copy Paper 5-Ream", "Notebook 3-Pack", "Sticky Notes 12-Pack"],
         "Binders": ["Ring Binder", "Presentation Binder"],
         "Writing": ["Gel Pens 10-Pack", "Marker Set", "Fountain Pen"]},
        (4, 60), (0.30, 0.45), 0.02),
    "Accessories": (
        {"Cables": ["USB-C Cable 2m", "HDMI Cable", "Charging Hub"],
         "Cases": ["Laptop Sleeve", "Phone Case", "Tablet Folio"],
         "Peripherals": ["Wireless Mouse", "Mechanical Keyboard", "Webcam HD", "Monitor Stand"]},
        (10, 180), (0.40, 0.55), 0.04),
}
BRANDS = ["Nordline", "Apex", "Brightwave", "Kestrel", "Orbis", "Vantage"]

products = []
pid = 1
for cat, (subs, (pmin, pmax), (mmin, mmax), _) in CATALOG.items():
    for sub, names in subs.items():
        for name in names:
            for tier, mult in (("Standard", 1.0), ("Premium", 1.6)):
                price = round(random.uniform(pmin, pmax * 0.65) * mult, 2)
                margin = random.uniform(mmin, mmax)
                cost = round(price * (1 - margin), 2)
                products.append({
                    "ProductID": f"P{pid:04d}",
                    "ProductName": f"{name} {tier}",
                    "Category": cat,
                    "SubCategory": sub,
                    "Brand": random.choice(BRANDS),
                    "Tier": tier,
                    "ListPrice": price,
                    "UnitCost": cost,
                })
                pid += 1

# Popularity: cheap items sell more often
for p in products:
    p["_w"] = 1 / (p["ListPrice"] ** 0.45)

# ---------------------------------------------------------------- Customers
FIRST = ["James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael", "Linda", "David",
         "Elizabeth", "William", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas",
         "Sarah", "Carlos", "Maria", "Wei", "Priya", "Ahmed", "Fatima", "Kenji", "Aisha",
         "Lucas", "Sofia", "Daniel", "Emma", "Noah", "Olivia", "Arjun", "Mei", "Omar", "Chloe"]
LAST = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Lee", "Patel", "Nguyen", "Kim", "Chen", "Khan", "Lopez",
        "Wilson", "Anderson", "Taylor", "Thomas", "Moore", "Clark", "Lewis", "Walker", "Young"]
SEGMENTS = [("Consumer", 0.60), ("Small Business", 0.25), ("Corporate", 0.15)]
AGE_GROUPS = [("18-24", 0.12), ("25-34", 0.28), ("35-44", 0.25), ("45-54", 0.18),
              ("55-64", 0.11), ("65+", 0.06)]


def pick(weighted):
    items, weights = zip(*weighted)
    return random.choices(items, weights)[0]


customers = []
N_CUSTOMERS = 4000
for i in range(1, N_CUSTOMERS + 1):
    home = random.choice(PHYSICAL)
    signup = START - timedelta(days=random.randint(0, 900)) + timedelta(days=random.randint(0, 600))
    customers.append({
        "CustomerID": f"C{i:05d}",
        "CustomerName": f"{random.choice(FIRST)} {random.choice(LAST)}",
        "Segment": pick(SEGMENTS),
        "Gender": random.choices(["Female", "Male", "Other"], [49, 49, 2])[0],
        "AgeGroup": pick(AGE_GROUPS),
        "City": home[2],
        "State": home[3],
        "Region": home[4],
        "HomeStoreID": home[0],
        "SignupDate": signup.isoformat(),
        "_loyalty": random.paretovariate(1.6),  # a few customers buy a lot
    })

# ---------------------------------------------------------------- Sales
MONTH_SEASON = {1: 0.80, 2: 0.78, 3: 0.92, 4: 0.95, 5: 1.00, 6: 0.98,
                7: 0.96, 8: 1.05, 9: 0.97, 10: 1.05, 11: 1.40, 12: 1.65}
WEEKDAY = {0: 0.9, 1: 0.88, 2: 0.92, 3: 0.97, 4: 1.12, 5: 1.25, 6: 1.05}
BASE_ORDERS_PER_DAY = 38
PAYMENTS = [("Credit Card", 0.52), ("Debit Card", 0.22), ("Digital Wallet", 0.18), ("Cash", 0.08)]

sales, returns = [], []
order_no, line_no = 100000, 0
cust_weights = [c["_loyalty"] for c in customers]
prod_weights = [p["_w"] for p in products]

d = START
while d <= END:
    t = (d - START).days / 365
    growth = 1.15 ** t
    n_orders = int(random.gauss(BASE_ORDERS_PER_DAY * growth * MONTH_SEASON[d.month] * WEEKDAY[d.weekday()], 4))
    online_share = 0.30 + 0.10 * t          # online grows from 30% to ~50%
    for _ in range(max(n_orders, 0)):
        order_no += 1
        cust = random.choices(customers, cust_weights)[0]
        if random.random() < online_share:
            store, channel = STORES[-1], "Online"
        else:
            store = next(s for s in STORES if s[0] == cust["HomeStoreID"]) if random.random() < 0.8 \
                else random.choice(PHYSICAL)
            # regional strength: reroll weaker regions sometimes
            if random.random() > REGION_WEIGHT[store[4]] / 1.25:
                store = random.choice(PHYSICAL)
            channel = "In-Store"
        # South slump in 2025
        if d.year == 2025 and store[4] == "South" and random.random() < 0.25:
            continue
        payment = pick(PAYMENTS) if channel == "In-Store" else pick(PAYMENTS[:3])
        ship_days = 0 if channel == "In-Store" else random.choices([1, 2, 3, 4, 5, 7], [10, 30, 28, 15, 10, 7])[0]
        n_lines = random.choices([1, 2, 3, 4, 5], [45, 28, 15, 8, 4])[0]
        promo = d.month in (11, 12) or random.random() < 0.12
        for prod in random.choices(products, prod_weights, k=n_lines):
            line_no += 1
            qty = random.choices([1, 2, 3, 4, 5, 6, 8, 10], [55, 20, 9, 6, 4, 3, 2, 1])[0]
            if prod["Category"] == "Office Supplies" or cust["Segment"] != "Consumer":
                qty = qty * random.choice([1, 1, 2, 3])
            if promo:
                disc = random.choice([0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.40])
            else:
                disc = random.choices([0, 0.05, 0.10, 0.15, 0.20], [60, 15, 12, 8, 5])[0]
            price = round(prod["ListPrice"] * random.uniform(0.97, 1.03), 2)
            gross = round(price * qty, 2)
            net = round(gross * (1 - disc), 2)
            cost = round(prod["UnitCost"] * qty, 2)
            sales.append({
                "OrderLineID": f"L{line_no:07d}",
                "OrderID": f"SO{order_no}",
                "OrderDate": d.isoformat(),
                "ShipDate": (d + timedelta(days=ship_days)).isoformat(),
                "CustomerID": cust["CustomerID"],
                "ProductID": prod["ProductID"],
                "StoreID": store[0],
                "Channel": channel,
                "PaymentMethod": payment,
                "Quantity": qty,
                "UnitPrice": price,
                "DiscountPct": disc,
                "GrossAmount": gross,
                "SalesAmount": net,
                "CostAmount": cost,
                "Profit": round(net - cost, 2),
            })
            rr = CATALOG[prod["Category"]][3] * (1.6 if channel == "Online" else 1.0)
            if random.random() < rr:
                rdate = d + timedelta(days=random.randint(3, 30))
                if rdate <= END:
                    returns.append({
                        "ReturnID": f"R{len(returns) + 1:06d}",
                        "OrderLineID": f"L{line_no:07d}",
                        "ReturnDate": rdate.isoformat(),
                        "ReturnReason": pick([("Defective", 0.30), ("Changed Mind", 0.28),
                                              ("Wrong Item", 0.14), ("Better Price Elsewhere", 0.12),
                                              ("Arrived Late", 0.16 if channel == "Online" else 0.01)]),
                        "RefundAmount": net,
                    })
    d += timedelta(days=1)

# ---------------------------------------------------------------- Targets
# Targets: last year's actual for that region/month +12%. 2024 targets are based on an assumed 2023.
actual = {}
store_region = {s[0]: s[4] for s in STORES}
for s in sales:
    key = (s["OrderDate"][:7], store_region[s["StoreID"]])
    actual[key] = actual.get(key, 0) + s["SalesAmount"]
targets = []
for (ym, region), amt in sorted(actual.items()):
    y, m = int(ym[:4]), int(ym[5:])
    if y == 2024:
        tgt = amt * random.uniform(0.92, 1.06)
    else:
        # Planners expected stores to lose share to online in 2025
        prev = actual.get((f"2024-{m:02d}", region), amt)
        factor = {"Online": 1.28, "West": 0.82, "Central": 0.80, "East": 0.81, "South": 0.86}[region]
        tgt = prev * factor * random.uniform(0.97, 1.03)
    targets.append({"MonthStart": f"{ym}-01", "Region": region, "TargetSales": round(tgt, -2)})


# ---------------------------------------------------------------- Write
def write(name, rows, drop=()):
    cols = [k for k in rows[0] if k not in drop]
    with open(OUT / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{name:15s} {len(rows):>8,} rows")


write("Products.csv", products, drop=("_w",))
write("Customers.csv", customers, drop=("_loyalty",))
write("Stores.csv", [dict(zip(["StoreID", "StoreName", "City", "State", "Region", "OpenDate", "StoreType"], s))
                     for s in STORES])
write("Sales.csv", sales)
write("Returns.csv", returns)
write("Targets.csv", targets)
print(f"\nTotal revenue: {sum(s['SalesAmount'] for s in sales):,.0f}   "
      f"Profit: {sum(s['Profit'] for s in sales):,.0f}")
