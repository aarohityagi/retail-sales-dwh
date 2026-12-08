"""Generate deliberately MESSY raw source data for the ETL project.

Outputs (in data/raw/):
  orders_raw.csv      - order lines with mixed date formats, currency symbols, duplicates, bad rows
  products_raw.csv    - product catalogue with inconsistent casing / whitespace
  customers_raw.jsonl - semi-structured JSON lines (one JSON document per line)

Standard library only. Deterministic (seeded) so results are reproducible.
"""
import csv
import json
import random
import calendar
import datetime as dt
from pathlib import Path

CATALOG = {
    "Electronics": [
        ("Phones", [("Smartphone X1", 24999), ("Smartphone Lite", 12999), ("Flagship Pro", 69999)]),
        ("Laptops", [("Laptop Air 13", 54999), ("Laptop Pro 15", 89999), ("Gaming Laptop G5", 99999)]),
        ("Audio", [("Wireless Earbuds", 3999), ("Bluetooth Speaker", 2999), ("Studio Headphones", 8999)]),
    ],
    "Furniture": [
        ("Chairs", [("Ergo Office Chair", 8999), ("Visitor Chair", 3499), ("Gaming Chair", 11999)]),
        ("Tables", [("Standing Desk", 18999), ("Coffee Table", 5999), ("Study Table", 6999)]),
        ("Storage", [("Bookshelf", 7499), ("Filing Cabinet", 6499), ("Wardrobe", 15999)]),
    ],
    "Appliances": [
        ("Kitchen", [("Air Fryer", 7999), ("Mixer Grinder", 4499), ("Microwave", 10999)]),
        ("Cooling", [("Split AC 1.5T", 38999), ("Tower Fan", 5499), ("Air Cooler", 8499)]),
        ("Cleaning", [("Robot Vacuum", 21999), ("Vacuum Cleaner", 9999), ("Steam Mop", 6999)]),
    ],
    "Stationery": [
        ("Paper", [("A4 Paper Ream", 350), ("Notebook Pack", 450), ("Sticky Notes", 199)]),
        ("Writing", [("Gel Pen Box", 299), ("Marker Set", 399), ("Fountain Pen", 1299)]),
        ("Organizers", [("Desk Organizer", 899), ("File Folder Set", 599), ("Planner 2024", 749)]),
    ],
    "Accessories": [
        ("Cables", [("USB-C Cable", 499), ("HDMI Cable", 699), ("Charging Dock", 2499)]),
        ("Bags", [("Laptop Backpack", 2999), ("Messenger Bag", 2199), ("Travel Duffel", 3499)]),
        ("Peripherals", [("Wireless Mouse", 999), ("Mechanical Keyboard", 4499), ("Webcam HD", 2999)]),
    ],
}

CITIES = [  # city, state, region, weight  (all single-word names on purpose, see README limitations)
    ("Jaipur", "Rajasthan", "North", 8), ("Delhi", "Delhi", "North", 14),
    ("Mumbai", "Maharashtra", "West", 16), ("Pune", "Maharashtra", "West", 9),
    ("Ahmedabad", "Gujarat", "West", 7), ("Bengaluru", "Karnataka", "South", 15),
    ("Hyderabad", "Telangana", "South", 10), ("Kochi", "Kerala", "South", 5),
    ("Patna", "Bihar", "East", 4), ("Bhubaneswar", "Odisha", "East", 3),
]
FIRST = ["Aarav", "Vivaan", "Aditya", "Ishaan", "Rohan", "Kabir", "Arjun", "Ananya", "Diya", "Saanvi",
         "Meera", "Isha", "Priya", "Neha", "Kavya", "Riya", "Sneha", "Tara", "Nikhil", "Rahul"]
LAST = ["Sharma", "Verma", "Gupta", "Singh", "Patel", "Reddy", "Nair", "Iyer", "Mehta", "Joshi",
        "Kumar", "Das", "Rao", "Shah", "Bose", "Khan", "Chopra", "Malhotra", "Jain", "Saxena"]
SEGMENTS = ["Consumer", "Corporate", "Startup"]

YEAR_GROWTH = {2022: 1.00, 2023: 1.18, 2024: 1.30}
SEASON = [0.90, 0.85, 0.95, 0.90, 0.95, 0.90, 0.85, 0.95, 1.00, 1.25, 1.40, 1.20]
CAT_WEIGHTS = {
    2022: {"Electronics": 30, "Furniture": 20, "Appliances": 20, "Stationery": 15, "Accessories": 15},
    2023: {"Electronics": 34, "Furniture": 19, "Appliances": 21, "Stationery": 13, "Accessories": 13},
    2024: {"Electronics": 38, "Furniture": 17, "Appliances": 22, "Stationery": 10, "Accessories": 13},
}
PRICE_CREEP = {2022: 1.00, 2023: 1.04, 2024: 1.08}
CHANNELS = {
    "online": ["Online", "online ", "WEB", "E-commerce"],
    "store": ["Store", "retail", "In-Store "],
    "partner": ["Partner", "partner "],
}
CHANNEL_W = [("online", 50), ("store", 35), ("partner", 15)]


def messy_case(rng, s):
    return rng.choice([s, s, s, s.lower(), s.upper(), f"  {s} ", f"{s}  "])


def fmt_date(rng, d):
    r = rng.random()
    if r < 0.70:
        return d.isoformat()
    if r < 0.90:
        return d.strftime("%d/%m/%Y")
    return f"{d.day:02d}-{calendar.month_abbr[d.month]}-{d.year}"


def fmt_price(rng, p):
    return rng.choice([f"{p:.2f}", f"{p:.2f}", f"{p:,.2f}", f"${p:,.2f}", f"\u20b9{p:,.0f}"])


def main(out_dir="data/raw", seed=42, n_orders=8000, n_customers=600):
    rng = random.Random(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # ---------------- products ----------------
    products, pid = [], 0
    for cat, subs in CATALOG.items():
        for sub, items in subs:
            for name, price in items:
                pid += 1
                products.append({"id": f"P{pid:03d}", "name": name, "cat": cat, "sub": sub, "price": price})
    prod_rows = []
    for p in products:
        cost = round(p["price"] * rng.uniform(0.55, 0.70), 2)
        prod_rows.append([messy_case(rng, p["id"]).strip() if rng.random() < .8 else f" {p['id']} ",
                          f" {p['name']} " if rng.random() < .1 else p["name"],
                          rng.choice([p["cat"], p["cat"].lower(), p["cat"].upper()]),
                          rng.choice([p["sub"], p["sub"].lower(), f" {p['sub']}"]),
                          rng.choice([f"{cost:.2f}", f"${cost:,.2f}"])])
    prod_rows += rng.sample(prod_rows, 2)  # duplicate catalogue rows
    with open(out / "products_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "product_name", "category", "sub_category", "unit_cost"])
        w.writerows(prod_rows)

    # ---------------- customers (semi-structured JSON lines) ----------------
    customers = []
    cust_info = {}
    lines = []
    for i in range(1, n_customers + 1):
        city, state, region, _ = rng.choices(CITIES, weights=[c[3] for c in CITIES])[0]
        first, last = rng.choice(FIRST), rng.choice(LAST)
        cid = f"C{i:04d}"
        # Realistic customer lifecycle: 40% are legacy customers (signed up before 2022); the rest
        # join gradually through 2024 (ramping up). ~70% eventually churn (exponential lifetime).
        if rng.random() < 0.40:
            signup = dt.date(2020, 1, 1) + dt.timedelta(days=rng.randint(0, 730))
        else:
            signup = dt.date(2022, 1, 1) + dt.timedelta(days=int(1000 * rng.random() ** 0.7))
        if rng.random() < 0.70:
            churn = max(signup, dt.date(2022, 1, 1)) + dt.timedelta(days=int(rng.expovariate(1 / 500)))
        else:
            churn = dt.date(2099, 1, 1)
        cust_info[cid] = (signup, churn, rng.lognormvariate(0, 0.9))  # (signup, churn, purchase propensity)
        doc = {
            "customer_id": cid if rng.random() > 0.03 else f" {cid.lower()} ",
            "name": messy_case(rng, f"{first} {last}"),
            "email": rng.choice([f"{first}.{last}{i}@example.com", f"{first}.{last}{i}@EXAMPLE.COM"]),
            "segment": messy_case(rng, rng.choice(SEGMENTS)),
            "city": messy_case(rng, city), "state": messy_case(rng, state), "region": messy_case(rng, region),
            "signup_date": signup.isoformat(),
        }
        customers.append(cid)
        lines.append(doc)
    for doc in rng.sample(lines, int(n_customers * 0.05)):  # later duplicate row wins (profile updated)
        d2 = dict(doc)
        d2["segment"] = rng.choice(SEGMENTS)
        lines.append(d2)
    with open(out / "customers_raw.jsonl", "w", encoding="utf-8") as f:
        for doc in lines:
            f.write(json.dumps(doc) + "\n")
    # a corrupt line to prove the ETL handles invalid JSON
    with open(out / "customers_raw.jsonl", "a", encoding="utf-8") as f:
        f.write("{this is not valid json\n")

    # ---------------- orders ----------------
    ym, wts = [], []
    for y, g in YEAR_GROWTH.items():
        for m in range(1, 13):
            ym.append((y, m))
            wts.append(g * SEASON[m - 1])
    prod_by_cat = {}
    for p in products:
        prod_by_cat.setdefault(p["cat"], []).append(p)

    orders = []
    for y, m in rng.choices(ym, weights=wts, k=n_orders):
        day = rng.randint(1, calendar.monthrange(y, m)[1])
        d = dt.date(y, m, day)
        cat = rng.choices(list(CAT_WEIGHTS[y]), weights=list(CAT_WEIGHTS[y].values()))[0]
        plist = prod_by_cat[cat]
        p = rng.choices(plist, weights=[1 / p["price"] ** 0.3 for p in plist])[0]
        price = round(p["price"] * PRICE_CREEP[y] * rng.uniform(0.97, 1.03), 2)
        if p["price"] < 1500:
            qty = rng.choices(range(1, 21), weights=[20 - i for i in range(20)])[0]
        elif p["price"] > 20000:
            qty = rng.choice([1, 1, 1, 2])
        else:
            qty = rng.choice([1, 1, 2, 2, 3, 4])
        disc = rng.choice([0, 0, 5, 10, 10, 15, 20] if m in (10, 11) else [0, 0, 0, 5, 5, 10])
        ch_key = rng.choices([c[0] for c in CHANNEL_W], weights=[c[1] for c in CHANNEL_W])[0]
        live = [c for c in customers if cust_info[c][0] <= d <= cust_info[c][1]] \
            or [c for c in customers if cust_info[c][0] <= d]
        orders.append({"d": d, "cust": rng.choices(live, weights=[cust_info[c][2] for c in live])[0], "pid": p["id"],
                       "qty": qty, "price": price, "disc": disc, "ch": rng.choice(CHANNELS[ch_key])})
    orders.sort(key=lambda o: o["d"])

    rows = []
    for i, o in enumerate(orders, 1):
        cust, pid_, qty, d = o["cust"], o["pid"], str(o["qty"]), fmt_date(rng, o["d"])
        r = rng.random()
        if r < 0.03: cust = cust.lower()
        elif r < 0.06: cust = f" {cust} "
        if rng.random() < 0.03: pid_ = f" {pid_.lower()} "
        disc = "" if o["disc"] == 0 and rng.random() < .5 else rng.choice([f"{o['disc']}", f"{o['disc']}%"])
        bad = rng.random()
        if bad < 0.005: cust = "C9999"            # unknown customer
        elif bad < 0.008: qty = rng.choice(["-1", "0", "abc", ""])   # bad quantity
        elif bad < 0.010: d = "2099-01-01"        # out-of-range date
        elif bad < 0.012: d = "31/02/2023"        # impossible date
        rows.append([f"ORD-{i:06d}", d, cust, pid_, qty, fmt_price(rng, o["price"]), disc, o["ch"]])
    rows += [list(r) for r in rng.sample(rows, int(len(rows) * 0.015))]  # exact duplicates
    rng.shuffle(rows)
    with open(out / "orders_raw.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "order_date", "customer_id", "product_id", "quantity",
                    "unit_price", "discount_pct", "channel"])
        w.writerows(rows)
    print(f"[generate] orders={len(rows)} products={len(prod_rows)} customer_docs={len(lines)}+1 corrupt -> {out}")


if __name__ == "__main__":
    main()
