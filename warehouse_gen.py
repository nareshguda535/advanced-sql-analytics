"""Generate a small star-schema warehouse, deterministically (seed 42).

Schema:
  dim_customer(customer_id, tier, country, signup_month, signup_date_key)
  dim_product(product_id, product_name, category, unit_price)
  dim_date(date_key, full_date, year_month)   -- date_key = days since 2025-01-01
  fact_orders(order_id, customer_id, product_id, date_key, year_month, quantity, amount)
  fact_events(event_id, user_id, step)        -- funnel: visit/signup/cart/purchase

Every customer places at least one order in their signup month, then keeps
ordering in later months with decaying probability — so cohort retention,
RFM and monthly GMV all show real patterns. Dates are stored both as a
'YYYY-MM' string and an integer day key, which keeps every SQL model in
sql/ portable across DuckDB and SQLite.
"""
from __future__ import annotations

import random
from datetime import date, timedelta

EPOCH = date(2025, 1, 1)
PRODUCTS = [
    ("Aurora Headphones", "Audio", 129.0),
    ("Pulse Speaker", "Audio", 79.0),
    ("Trail Backpack", "Outdoors", 99.0),
    ("Summit Tent", "Outdoors", 249.0),
    ("Ergo Chair", "Office", 299.0),
    ("Mech Keyboard", "Office", 149.0),
    ("Chef Knife Set", "Kitchen", 119.0),
    ("Espresso Maker", "Kitchen", 349.0),
]
TIERS = ["standard", "silver", "gold"]
COUNTRIES = ["US", "CA", "GB", "DE", "IN"]


def _date_key(d: date) -> int:
    return (d - EPOCH).days


def _month_str(d: date) -> str:
    return d.strftime("%Y-%m")


DDL = [
    "DROP TABLE IF EXISTS dim_customer",
    "DROP TABLE IF EXISTS dim_product",
    "DROP TABLE IF EXISTS dim_date",
    "DROP TABLE IF EXISTS fact_orders",
    "DROP TABLE IF EXISTS fact_events",
    """CREATE TABLE dim_customer (customer_id INTEGER, tier VARCHAR,
       country VARCHAR, signup_month VARCHAR, signup_date_key INTEGER)""",
    """CREATE TABLE dim_product (product_id INTEGER, product_name VARCHAR,
       category VARCHAR, unit_price DOUBLE)""",
    "CREATE TABLE dim_date (date_key INTEGER, full_date VARCHAR, year_month VARCHAR)",
    """CREATE TABLE fact_orders (order_id INTEGER, customer_id INTEGER,
       product_id INTEGER, date_key INTEGER, year_month VARCHAR,
       quantity INTEGER, amount DOUBLE)""",
    "CREATE TABLE fact_events (event_id INTEGER, user_id INTEGER, step VARCHAR)",
]


def build(con) -> dict:
    """Create tables and load data through a DB-API connection.

    Uses only portable DB-API calls (execute per statement, parameterised
    inserts) so the same code drives DuckDB and sqlite3.
    """
    cur = con.cursor()
    for statement in DDL:
        cur.execute(statement)
    rng = random.Random(42)

    for pid, (name, category, price) in enumerate(PRODUCTS, start=1):
        cur.execute("INSERT INTO dim_product VALUES (?, ?, ?, ?)", (pid, name, category, price))

    day = EPOCH
    while day <= date(2025, 12, 31):
        cur.execute("INSERT INTO dim_date VALUES (?, ?, ?)",
                    (_date_key(day), day.isoformat(), _month_str(day)))
        day += timedelta(days=1)

    customers = []
    for cid in range(1, 121):
        signup_month_idx = rng.randrange(0, 6)  # Jan..Jun 2025 cohorts
        signup = date(2025, signup_month_idx + 1, rng.randrange(1, 29))
        customers.append((cid, signup))
        cur.execute(
            "INSERT INTO dim_customer VALUES (?, ?, ?, ?, ?)",
            (cid, rng.choice(TIERS), rng.choice(COUNTRIES), _month_str(signup), _date_key(signup)),
        )

    order_id = 0
    for cid, signup in customers:
        for month_offset in range(0, 12 - signup.month + 1):
            if month_offset > 0 and rng.random() > 0.85 ** month_offset:
                continue  # retention decay
            n_orders = 1 if month_offset == 0 else rng.randrange(1, 3)
            for _ in range(n_orders):
                order_date = date(2025, signup.month + month_offset, rng.randrange(1, 29))
                pid = rng.randrange(1, len(PRODUCTS) + 1)
                qty = rng.randrange(1, 4)
                amount = round(PRODUCTS[pid - 1][2] * qty, 2)
                order_id += 1
                cur.execute(
                    "INSERT INTO fact_orders VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (order_id, cid, pid, _date_key(order_date), _month_str(order_date), qty, amount),
                )

    # Funnel: nested subsets so counts strictly decrease step to step.
    visitors = list(range(1, 501))
    signed_up = sorted(rng.sample(visitors, 320))
    carted = sorted(rng.sample(signed_up, 210))
    purchased = sorted(rng.sample(carted, 130))
    event_id = 0
    for step, users in (("visit", visitors), ("signup", signed_up),
                        ("cart", carted), ("purchase", purchased)):
        for uid in users:
            event_id += 1
            cur.execute("INSERT INTO fact_events VALUES (?, ?, ?)", (event_id, uid, step))

    con.commit()
    return {"customers": len(customers), "orders": order_id, "events": event_id}
