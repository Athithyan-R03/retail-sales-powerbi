"""Summarise the CSVs into website/data.js for the web dashboard.   python build_web.py"""
import csv
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).parent


def read(name):
    with open(ROOT / "data" / f"{name}.csv", encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


products = {r["ProductID"]: r for r in read("Products")}
region_of = {r["StoreID"]: r["Region"] for r in read("Stores")}
returns = {r["OrderLineID"]: r for r in read("Returns")}

cube = defaultdict(lambda: [0, 0, 0, 0, 0])   # sales, profit, lines, loss lines, returned lines
orders = defaultdict(set)                     # an order can span categories, so "All" is counted separately
reasons = defaultdict(int)
items = defaultdict(lambda: [0, 0])

for r in read("Sales"):
    month, region = r["OrderDate"][:7], region_of[r["StoreID"]]
    product = products[r["ProductID"]]
    cat = product["Category"]
    sales, profit, disc = float(r["SalesAmount"]), float(r["Profit"]), float(r["DiscountPct"])
    band = 0 if disc == 0 else 1 if disc <= 0.10 else 2 if disc <= 0.20 else 3
    returned = returns.get(r["OrderLineID"])
    for i, v in enumerate((sales, profit, 1, profit < 0, returned is not None)):
        cube[month, region, cat, band][i] += v
    orders[month, region, cat].add(r["OrderID"])
    orders[month, region, "All"].add(r["OrderID"])
    if returned:
        reasons[month[:4], region, cat, returned["ReturnReason"]] += 1
    item = items[month[:4], region, cat, product["ProductName"]]
    item[0] += sales
    item[1] += profit

targets = defaultdict(float)
for r in read("Targets"):
    targets[r["MonthStart"][:4], r["Region"]] += float(r["TargetSales"])

data = {
    "cube": [[*k, *(round(v) if i > 1 else round(v, 2) for i, v in enumerate(vals))] for k, vals in sorted(cube.items())],
    "orders": [[*k, len(v)] for k, v in sorted(orders.items())],
    "reasons": [[*k, v] for k, v in sorted(reasons.items())],
    "products": [[*k, round(s, 2), round(p, 2)] for k, (s, p) in sorted(items.items())],
    "targets": [[*k, v] for k, v in sorted(targets.items())],
}
out = ROOT / "website" / "data.js"
out.write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8")
print(f"Wrote {out} ({out.stat().st_size / 1024:.0f} KB)")
