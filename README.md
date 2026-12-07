# Advanced SQL Analytics — Cohort, Funnel, RFM & Window Functions

A SQL-first analytics pack over a generated star-schema warehouse
(customers, products, dates, orders, funnel events). The analytics live in
named `.sql` models — the Python is only a warehouse generator, a runner,
and a verifier.

## The models (in `sql/`)

| Model | Techniques |
|---|---|
| `cohort_retention.sql` | cohort × month matrix, month-number arithmetic, `COUNT(DISTINCT)` |
| `funnel_conversion.sql` | CTEs, cross join against the funnel top, step ordering with `CASE` |
| `rfm_segmentation.sql` | recency/frequency/monetary aggregation, segment bucketing with `CASE` |
| `product_rankings.sql` | `RANK()` and share-of-total window functions per month |
| `monthly_gmv_growth.sql` | `LAG()` window function, month-over-month growth |

## What it demonstrates

- Star-schema modelling (dimension/fact design) with a deterministic
  generator: customers keep ordering with decaying probability, so the
  cohort and RFM outputs show real patterns, not noise
- Portable SQL: dates are carried as `YYYY-MM` strings and integer day
  keys, so every model runs unchanged on **DuckDB** and on **SQLite**
- Verified analytics: the runner asserts the funnel strictly decreases,
  RFM segments cover every ordering customer, cohort month-0 equals the
  full customer base, and every month has a rank-1 product

## Tech stack

SQL · DuckDB (SQLite fallback) · Python runner

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt   # duckdb; sqlite3 fallback needs nothing
```

## Run the demo

```bash
python demo.py
```

Builds the warehouse in memory, runs all five models, prints headline
results per model, and ends with a PASS/FAIL verification list.

## Project structure

```
warehouse_gen.py   deterministic star-schema generator (seed 42)
sql/*.sql          the five named analytical models
demo.py            runner + verification + summary printing
```

## Skills demonstrated

Advanced SQL (CTEs, window functions, cohort/funnel/RFM analysis) ·
star-schema data modelling · DuckDB · analytics verification
