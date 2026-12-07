"""End-to-end demo: build the star-schema warehouse, run every SQL model in
sql/, verify the results, and print a summary.

Engine: DuckDB when installed, otherwise Python's built-in sqlite3 — the
SQL models are written to be portable across both.

    python demo.py
"""
from __future__ import annotations

from pathlib import Path

import warehouse_gen

ROOT = Path(__file__).parent
SQL_DIR = ROOT / "sql"
MODELS = [
    "cohort_retention",
    "funnel_conversion",
    "rfm_segmentation",
    "product_rankings",
    "monthly_gmv_growth",
]


def connect():
    try:
        import duckdb

        return duckdb.connect(":memory:"), "DuckDB"
    except ImportError:
        import sqlite3

        return sqlite3.connect(":memory:"), "sqlite3 (DuckDB not installed)"


def run_model(con, name: str) -> list[tuple]:
    sql = (SQL_DIR / f"{name}.sql").read_text()
    return con.execute(sql).fetchall()


def main() -> None:
    con, engine = connect()
    print(f"Engine: {engine}")
    counts = warehouse_gen.build(con)
    print(f"Warehouse loaded: {counts['customers']} customers, "
          f"{counts['orders']} orders, {counts['events']} funnel events\n")

    results = {name: run_model(con, name) for name in MODELS}
    checks: list[tuple[str, bool]] = []

    # --- cohort retention ---
    cohort = results["cohort_retention"]
    month0 = sum(r[3] for r in cohort if r[2] == 0)
    checks.append((f"cohort: month-0 active customers = {month0} "
                   f"(= all {counts['customers']} customers)", month0 == counts["customers"]))
    jan = [r for r in cohort if r[0] == "2025-01"][:4]
    print("Cohort retention (2025-01 cohort, first months):")
    for r in jan:
        print(f"  month +{r[2]}: {r[3]} active customers")

    # --- funnel ---
    funnel = results["funnel_conversion"]
    users = [r[1] for r in funnel]
    checks.append((f"funnel: strictly decreasing users {users}",
                   all(a > b for a, b in zip(users, users[1:]))))
    print("\nFunnel conversion:")
    for step, n, pct in funnel:
        print(f"  {step:<9} {n:>4} users  ({pct}% of visits)")

    # --- RFM ---
    rfm = results["rfm_segmentation"]
    total_rfm = sum(r[1] for r in rfm)
    checks.append((f"RFM: segments cover {total_rfm} ordering customers",
                   total_rfm == counts["customers"]))
    print("\nRFM segments:")
    for segment, n, avg_monetary in rfm:
        print(f"  {segment:<12} {n:>3} customers  avg spend ${avg_monetary:,.2f}")

    # --- product rankings ---
    rankings = results["product_rankings"]
    months = {r[0] for r in rankings}
    top_ok = all(
        any(r[0] == m and r[4] == 1 for r in rankings) for m in months
    )
    checks.append((f"product rankings: a rank-1 product exists in all {len(months)} months", top_ok))
    print(f"\nProduct rankings: {len(rankings)} product-month rows across {len(months)} months")
    for r in [x for x in rankings if x[4] == 1][:3]:
        print(f"  {r[0]} #1: {r[2]} (${r[3]:,.2f}, {r[5]:.1%} of month)")

    # --- monthly GMV growth ---
    gmv = results["monthly_gmv_growth"]
    checks.append((f"GMV: {len(gmv)} months, first month has no previous (NULL)",
                   gmv[0][2] is None and len(gmv) == len(months)))
    print("\nMonthly GMV:")
    for month, total, _prev, growth in gmv[:4]:
        growth_txt = "n/a" if growth is None else f"{growth:+.2f}%"
        print(f"  {month}: ${total:,.2f}  (MoM {growth_txt})")

    print("\nVerification:")
    for label, ok in checks:
        print(f"  [{'PASS' if ok else 'FAIL'}] {label}")
    if not all(ok for _, ok in checks):
        raise SystemExit("One or more verification checks FAILED")
    print("Demo complete — all SQL models ran and verified.")


if __name__ == "__main__":
    main()
