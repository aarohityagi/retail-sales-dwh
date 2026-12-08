"""Pipeline tests. Run:  python -m unittest discover -s tests -v
Builds the warehouse once, then asserts business-critical properties of the data and marts."""
import sqlite3
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "warehouse" / "retail_dw.db"


class PipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for script in ("run_etl.py", "build_dashboard.py"):
            r = subprocess.run([sys.executable, str(ROOT / "src" / script)], capture_output=True, text=True)
            assert r.returncode == 0, f"{script} failed:\n{r.stdout}\n{r.stderr}"
        cls.conn = sqlite3.connect(DB)

    def q(self, sql):
        return self.conn.execute(sql).fetchone()[0]

    # ---- ETL / data quality
    def test_row_reconciliation(self):
        raw = self.q("SELECT COUNT(*) FROM stg_orders_raw")
        clean = self.q("SELECT COUNT(*) FROM stg_orders_clean")
        rej = self.q("SELECT COUNT(*) FROM dq_rejects WHERE source_table='orders'")
        self.assertEqual(raw, clean + rej)

    def test_every_injected_defect_is_caught(self):
        reasons = {r[0] for r in self.conn.execute("SELECT DISTINCT reason FROM dq_rejects")}
        for expected in ("duplicate_order_id", "invalid_date", "date_out_of_range", "invalid_quantity",
                         "unknown_customer", "invalid_json", "duplicate_superseded"):
            self.assertIn(expected, reasons)

    def test_channels_standardised(self):
        got = {r[0] for r in self.conn.execute("SELECT DISTINCT channel_name FROM dim_channel WHERE channel_key<>-1")}
        self.assertEqual(got, {"Online", "Retail Store", "Partner"})

    # ---- star schema
    def test_fact_grain_unique(self):
        self.assertEqual(self.q("SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_sales"), 0)

    def test_no_orphans_or_unknown_members_in_fact(self):
        for dim, key in [("dim_date", "date_key"), ("dim_customer", "customer_key"), ("dim_product", "product_key"),
                         ("dim_geography", "geography_key"), ("dim_channel", "channel_key")]:
            n = self.q(f"SELECT COUNT(*) FROM fact_sales f LEFT JOIN {dim} d ON d.{key}=f.{key} WHERE d.{key} IS NULL")
            self.assertEqual(n, 0, dim)
        self.assertEqual(self.q("SELECT COUNT(*) FROM fact_sales WHERE customer_key=-1 OR product_key=-1"), 0)

    def test_measure_identities(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM fact_sales WHERE ABS(net_sales-(gross_sales-discount_amount))>0.02"), 0)
        self.assertEqual(self.q("SELECT COUNT(*) FROM fact_sales WHERE ABS(profit-(net_sales-total_cost))>0.02"), 0)

    def test_date_dimension_complete(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM dim_date"), 1096)  # 2022-01-01..2024-12-31

    # ---- BI marts
    def test_monthly_mart_matches_fact(self):
        self.assertAlmostEqual(self.q("SELECT SUM(net_sales) FROM mart_monthly_kpi"),
                               self.q("SELECT SUM(net_sales) FROM fact_sales"), delta=1)
        self.assertEqual(self.q("SELECT COUNT(*) FROM mart_monthly_kpi"), 36)

    def test_rfm_covers_all_customers_with_valid_scores(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM mart_customer_rfm"),
                         self.q("SELECT COUNT(DISTINCT customer_key) FROM fact_sales"))
        self.assertEqual(self.q("SELECT COUNT(*) FROM mart_customer_rfm WHERE r_score NOT BETWEEN 1 AND 5 "
                                "OR f_score NOT BETWEEN 1 AND 5 OR m_score NOT BETWEEN 1 AND 5"), 0)
        self.assertGreaterEqual(self.q("SELECT COUNT(DISTINCT rfm_segment) FROM mart_customer_rfm"), 5)

    def test_pareto_is_monotonic_and_class_a_is_80_percent(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM mart_product_abc a JOIN mart_product_abc b "
                                "ON b.sales_rank = a.sales_rank + 1 WHERE b.cum_share_pct < a.cum_share_pct"), 0)
        self.assertAlmostEqual(self.q("SELECT MAX(cum_share_pct) FROM mart_product_abc"), 100.0, places=1)
        a_share = self.q("SELECT SUM(share_pct) FROM mart_product_abc WHERE abc_class='A'")
        self.assertGreaterEqual(a_share, 80.0)

    def test_cohort_month0_is_100_and_sizes_add_up(self):
        self.assertEqual(self.q("SELECT COUNT(*) FROM mart_cohort_retention WHERE q_offset=0 AND retention_pct<>100"), 0)
        self.assertEqual(self.q("SELECT SUM(cohort_size) FROM (SELECT DISTINCT cohort, cohort_size FROM mart_cohort_retention)"),
                         self.q("SELECT COUNT(DISTINCT customer_key) FROM fact_sales"))

    # ---- dashboard output
    def test_dashboard_file_is_self_contained(self):
        html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
        self.assertGreater(len(html), 20000)
        self.assertNotIn("http://", html.replace("http://www.w3.org", ""))
        self.assertNotIn("cdn.", html)
        self.assertNotIn("__DATA__", html)


if __name__ == "__main__":
    unittest.main()
