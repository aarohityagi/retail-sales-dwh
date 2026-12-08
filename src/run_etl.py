"""Run the full pipeline:  raw files -> staging -> clean -> star schema -> CSV exports.

Usage:
    python src/run_etl.py              # run everything (generates raw data if missing)
    python src/run_etl.py --regen      # force regenerating the raw data first
    python src/run_etl.py --query 1    # run query #1 from sql/06_analysis_queries.sql and print it

Standard library only (Python 3.9+, SQLite with JSON1 - bundled with normal Python builds).
"""
import argparse
import csv
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
EXPORTS = ROOT / "data" / "exports"
DB_PATH = ROOT / "warehouse" / "retail_dw.db"
SQL_DIR = ROOT / "sql"

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate_data  # noqa: E402

EXPORT_TABLES = ["fact_sales", "dim_date", "dim_customer", "dim_product", "dim_geography", "dim_channel",
                 "mart_monthly_kpi", "mart_customer_rfm", "mart_product_abc", "mart_cohort_retention"]


def run_script(conn, name):
    conn.executescript((SQL_DIR / name).read_text(encoding="utf-8"))
    print(f"[sql] {name} OK")


def load_raw(conn):
    """Land the raw files in staging tables *unchanged* (all text)."""
    with open(RAW / "orders_raw.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f); next(r)
        conn.executemany("INSERT INTO stg_orders_raw VALUES (?,?,?,?,?,?,?,?)", r)
    with open(RAW / "products_raw.csv", newline="", encoding="utf-8") as f:
        r = csv.reader(f); next(r)
        conn.executemany("INSERT INTO stg_products_raw VALUES (?,?,?,?,?)", r)
    with open(RAW / "customers_raw.jsonl", encoding="utf-8") as f:
        conn.executemany("INSERT INTO stg_customers_raw VALUES (?)",
                         [(line.rstrip("\n"),) for line in f if line.strip()])
    for t in ("stg_orders_raw", "stg_products_raw", "stg_customers_raw"):
        print(f"[load] {t}: {conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]} rows")


def checks(conn):
    q = lambda s: conn.execute(s).fetchone()[0]
    problems = []
    clean = q("SELECT COUNT(*) FROM stg_orders_clean")
    fact = q("SELECT COUNT(*) FROM fact_sales")
    raw = q("SELECT COUNT(*) FROM stg_orders_raw")
    rej = q("SELECT COUNT(*) FROM dq_rejects WHERE source_table='orders'")
    if clean != fact: problems.append(f"clean({clean}) != fact({fact})")
    if raw != clean + rej: problems.append(f"raw({raw}) != clean({clean}) + rejects({rej})")
    if q("SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_sales") != 0: problems.append("duplicate order_id in fact")
    for dim, key in [("dim_date", "date_key"), ("dim_customer", "customer_key"), ("dim_product", "product_key"),
                     ("dim_geography", "geography_key"), ("dim_channel", "channel_key")]:
        n = q(f"SELECT COUNT(*) FROM fact_sales f LEFT JOIN {dim} d ON d.{key}=f.{key} WHERE d.{key} IS NULL")
        if n: problems.append(f"{n} orphan rows vs {dim}")
    if q("SELECT COUNT(*) FROM fact_sales WHERE ABS(net_sales - (gross_sales - discount_amount)) > 0.02"):
        problems.append("net_sales != gross - discount")
    if q("SELECT COUNT(*) FROM fact_sales WHERE product_key=-1 OR customer_key=-1"):
        problems.append("fact rows pointing to Unknown member")
    # BI mart reconciliation
    cust_fact = q("SELECT COUNT(DISTINCT customer_key) FROM fact_sales WHERE customer_key <> -1")
    if q("SELECT COUNT(*) FROM mart_customer_rfm") != cust_fact: problems.append("RFM rows != distinct customers in fact")
    if q("SELECT COUNT(*) FROM mart_product_abc") != q("SELECT COUNT(DISTINCT product_key) FROM fact_sales WHERE product_key <> -1"):
        problems.append("ABC rows != distinct products in fact")
    if q("SELECT COUNT(*) FROM mart_product_abc WHERE abc_class NOT IN ('A','B','C')"): problems.append("bad ABC class")
    if abs(q("SELECT SUM(net_sales) FROM mart_product_abc") - q("SELECT SUM(net_sales) FROM fact_sales WHERE product_key <> -1")) > 1:
        problems.append("ABC net_sales != fact net_sales")
    if q("SELECT SUM(cohort_size) FROM (SELECT DISTINCT cohort, cohort_size FROM mart_cohort_retention)") != cust_fact:
        problems.append("cohort sizes != distinct customers")
    if q("SELECT COUNT(*) FROM mart_cohort_retention WHERE q_offset = 0 AND retention_pct <> 100.0"): problems.append("cohort q0 != 100%")
    if abs(q("SELECT SUM(net_sales) FROM mart_monthly_kpi") - q("SELECT SUM(net_sales) FROM fact_sales")) > 1:
        problems.append("monthly KPI mart != fact")
    print(f"[check] raw={raw} clean={clean} rejected={rej} fact={fact}")
    for row in conn.execute("SELECT source_table, reason, COUNT(*) FROM dq_rejects GROUP BY 1,2 ORDER BY 1,3 DESC"):
        print(f"        reject  {row[0]:<10} {row[1]:<22} {row[2]}")
    if problems:
        print("[check] FAILED:\n  - " + "\n  - ".join(problems)); sys.exit(1)
    print("[check] all data-quality checks passed")


def export(conn):
    EXPORTS.mkdir(parents=True, exist_ok=True)
    for t in EXPORT_TABLES + ["dq_rejects"]:
        cur = conn.execute(f"SELECT * FROM {t}")
        with open(EXPORTS / f"{t}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow([c[0] for c in cur.description]); w.writerows(cur)
    cur = conn.execute("SELECT * FROM v_sales_flat")
    with open(EXPORTS / "sales_flat.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow([c[0] for c in cur.description]); w.writerows(cur)
    print(f"[export] CSVs written to {EXPORTS}")


def run_query(n):
    text = (SQL_DIR / "06_analysis_queries.sql").read_text(encoding="utf-8")
    import re
    parts = re.split(r"(?m)^-- (?=\d+\. )", text)[1:]   # each block starts "N. title"
    blocks = [p.strip() for p in parts]
    if not 1 <= n <= len(blocks): sys.exit(f"query must be 1..{len(blocks)}")
    title, _, sql = blocks[n - 1].partition("\n")
    conn = sqlite3.connect(DB_PATH)
    cur = conn.execute(sql)
    print(title); print(" | ".join(c[0] for c in cur.description))
    for row in cur: print(" | ".join(str(v) for v in row))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--regen", action="store_true")
    ap.add_argument("--query", type=int)
    a = ap.parse_args()
    if a.query: return run_query(a.query)

    if a.regen or not (RAW / "orders_raw.csv").exists():
        generate_data.main(str(RAW))
    DB_PATH.parent.mkdir(exist_ok=True)
    if DB_PATH.exists(): DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("SELECT json_valid('{}')")
    except sqlite3.OperationalError:
        sys.exit("This Python's SQLite lacks JSON1. Upgrade Python (3.9+ official builds include it).")
    run_script(conn, "01_staging_schema.sql")
    load_raw(conn)
    for s in ("02_clean_staging.sql", "03_dimensions.sql", "04_fact_sales.sql", "05_views.sql", "07_bi_marts.sql"):
        run_script(conn, s)
    conn.commit()
    checks(conn)
    export(conn)
    conn.close()
    print(f"[done] warehouse: {DB_PATH}")


if __name__ == "__main__":
    main()
