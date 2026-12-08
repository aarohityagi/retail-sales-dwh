"""Build the interactive BI dashboard from the warehouse.

Reads  : warehouse/retail_dw.db   (run `python src/run_etl.py` first)
Writes : dashboard/index.html     self-contained (no CDN, no libraries, works offline / on GitHub Pages)
         docs/insights.md          business recommendations computed from the data
         data/exports/tableau_*.csv small pre-aggregated tables for a fast Tableau build

Usage:
    python src/build_dashboard.py
    python src/build_dashboard.py --repo https://github.com/<you>/retail-sales-dwh   # adds a footer link
"""
import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "warehouse" / "retail_dw.db"
TEMPLATE = ROOT / "src" / "dashboard_template.html"
OUT = ROOT / "dashboard" / "index.html"
EXPORTS = ROOT / "data" / "exports"
MONTHS = ["", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

RFM_ORDER = ["Champions", "Loyal", "Potential Loyalists", "New / Promising", "At Risk", "Hibernating"]
RFM_ACTIONS = {
    "Champions": "Reward and upsell: early access, referral programme, premium bundles.",
    "Loyal": "Cross-sell into higher-margin categories; keep service levels high.",
    "Potential Loyalists": "Nurture with targeted offers to lift purchase frequency.",
    "New / Promising": "Run an onboarding journey and a second-purchase incentive.",
    "At Risk": "Launch a win-back campaign before they lapse completely.",
    "Hibernating": "Low-cost reactivation only; stop paid marketing if no response.",
}


def rows(conn, sql, params=()):
    cur = conn.execute(sql, params)
    cols = [c[0] for c in cur.description]
    return [dict(zip(cols, r)) for r in cur]


def pct_change(a, b):
    return None if not a else 100.0 * (b - a) / a


def write_csv(name, data_rows):
    with open(EXPORTS / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(data_rows[0]))
        w.writeheader()
        w.writerows(data_rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="", help="GitHub repo URL to show as a footer link")
    args = ap.parse_args()
    if not DB.exists():
        sys.exit("warehouse/retail_dw.db not found. Run: python src/run_etl.py")
    conn = sqlite3.connect(DB)
    q1 = lambda s: conn.execute(s).fetchone()[0]

    # ------------------------------------------------------------ dimension lists
    products = rows(conn, "SELECT product_key, product_name AS name, category AS cat FROM dim_product "
                          "WHERE product_key <> -1 ORDER BY product_key")
    p_index = {p["product_key"]: i for i, p in enumerate(products)}
    regions = [r[0] for r in conn.execute("SELECT DISTINCT region FROM dim_geography WHERE geography_key<>-1 ORDER BY 1")]
    channels = [r[0] for r in conn.execute("SELECT channel_name FROM dim_channel WHERE channel_key<>-1 ORDER BY channel_key")]
    types = [r[0] for r in conn.execute("SELECT DISTINCT segment FROM dim_customer WHERE customer_key<>-1 ORDER BY 1")]
    years = [r[0] for r in conn.execute("SELECT DISTINCT year FROM dim_date d JOIN fact_sales f ON f.date_key=d.date_key ORDER BY 1")]
    cats = sorted({p["cat"] for p in products})

    # ------------------------------------------------------------ fact cuboid (all filters computed client-side)
    # row = [year, month, product_idx, region_idx, channel_idx, type_idx, discount_band, net, profit, gross, qty, orders]
    cub = conn.execute("""
        SELECT d.year, d.month, f.product_key, g.region, ch.channel_name, c.segment,
               CASE WHEN f.discount_pct = 0 THEN 0 WHEN f.discount_pct <= 0.05 THEN 1
                    WHEN f.discount_pct <= 0.10 THEN 2 ELSE 3 END AS band,
               ROUND(SUM(f.net_sales), 2), ROUND(SUM(f.profit), 2), ROUND(SUM(f.gross_sales), 2),
               SUM(f.quantity), COUNT(*)
        FROM fact_sales f
        JOIN dim_date d ON d.date_key = f.date_key
        JOIN dim_geography g ON g.geography_key = f.geography_key
        JOIN dim_channel ch ON ch.channel_key = f.channel_key
        JOIN dim_customer c ON c.customer_key = f.customer_key
        GROUP BY 1, 2, 3, 4, 5, 6, 7""")
    facts = [[y, m, p_index[pk], regions.index(rg), channels.index(chn), types.index(ty), b, n, pr, gr, qt, od]
             for (y, m, pk, rg, chn, ty, b, n, pr, gr, qt, od) in cub]

    # ------------------------------------------------------------ RFM
    rfm_rows = rows(conn, "SELECT * FROM mart_customer_rfm")
    total_rev = sum(r["monetary"] for r in rfm_rows)
    rfm_summary = []
    for seg in RFM_ORDER:
        s = [r for r in rfm_rows if r["rfm_segment"] == seg]
        if not s:
            continue
        rfm_summary.append({
            "segment": seg, "customers": len(s), "revenue": round(sum(r["monetary"] for r in s), 0),
            "share": round(100 * sum(r["monetary"] for r in s) / total_rev, 1),
            "avg_recency": round(sum(r["recency_days"] for r in s) / len(s), 0),
            "avg_orders": round(sum(r["frequency"] for r in s) / len(s), 1),
            "action": RFM_ACTIONS[seg]})
    grid = [[0] * 5 for _ in range(5)]
    for r in rfm_rows:
        grid[r["r_score"] - 1][r["f_score"] - 1] += 1

    # ------------------------------------------------------------ cohorts
    cohort = {}
    for r in rows(conn, "SELECT * FROM mart_cohort_retention ORDER BY cohort, q_offset"):
        c = cohort.setdefault(r["cohort"], {"cohort": r["cohort"], "size": r["cohort_size"], "ret": []})
        c["ret"].append(r["retention_pct"])
    cohort = list(cohort.values())

    # ------------------------------------------------------------ data quality summary
    dq = {
        "raw": q1("SELECT COUNT(*) FROM stg_orders_raw"),
        "clean": q1("SELECT COUNT(*) FROM stg_orders_clean"),
        "fact": q1("SELECT COUNT(*) FROM fact_sales"),
        "rejects": rows(conn, "SELECT source_table AS source, reason, COUNT(*) AS n FROM dq_rejects "
                              "GROUP BY 1, 2 ORDER BY 1, 3 DESC"),
    }
    dq["rejected"] = dq["raw"] - dq["clean"]

    # ------------------------------------------------------------ recommendations (all numbers from the data)
    last, prev = years[-1], years[-2]
    yearly = rows(conn, "SELECT d.year, ROUND(SUM(f.net_sales),0) net_sales, ROUND(SUM(f.profit),0) profit, COUNT(*) orders "
                        "FROM fact_sales f JOIN dim_date d ON d.date_key=f.date_key GROUP BY 1 ORDER BY 1")
    Y = {r["year"]: r for r in yearly}
    g_last = pct_change(Y[prev]["net_sales"], Y[last]["net_sales"])
    m_prev, m_last = (100 * Y[y]["profit"] / Y[y]["net_sales"] for y in (prev, last))

    def by(sql_dim, join, key):
        d = {}
        for r in rows(conn, f"SELECT {sql_dim} AS k, d.year, SUM(f.net_sales) AS v FROM fact_sales f "
                            f"JOIN dim_date d ON d.date_key=f.date_key {join} GROUP BY 1, 2"):
            d.setdefault(r["k"], {})[r["year"]] = r["v"]
        return d
    cat_d = by("p.category", "JOIN dim_product p ON p.product_key=f.product_key", "category")
    reg_d = by("g.region", "JOIN dim_geography g ON g.geography_key=f.geography_key", "region")
    ch_d = by("c.channel_name", "JOIN dim_channel c ON c.channel_key=f.channel_key", "channel")
    gr = lambda d: {k: pct_change(v.get(prev), v.get(last)) for k, v in d.items() if v.get(prev)}
    cat_g, reg_g = gr(cat_d), gr(reg_d)
    best_c, worst_c = max(cat_g, key=cat_g.get), min(cat_g, key=cat_g.get)
    best_r, worst_r = max(reg_g, key=reg_g.get), min(reg_g, key=reg_g.get)
    reg_share = 100 * reg_d[best_r][last] / sum(v[last] for v in reg_d.values())

    mon = {r["month"]: r["v"] for r in rows(conn, "SELECT d.month, SUM(f.net_sales) v FROM fact_sales f "
                                                  "JOIN dim_date d ON d.date_key=f.date_key WHERE d.year=? GROUP BY 1", (last,))}
    peak = sorted(sorted(mon, key=mon.get, reverse=True)[:2])
    peak_share = 100 * sum(mon[m] for m in peak) / sum(mon.values())

    disc = {r["band"]: r for r in rows(conn, "SELECT CASE WHEN discount_pct=0 THEN '0%' WHEN discount_pct<=0.05 THEN '1-5%' "
                                             "WHEN discount_pct<=0.10 THEN '6-10%' ELSE '>10%' END band, COUNT(*) lines, "
                                             "ROUND(SUM(net_sales),0) net_sales, ROUND(100.0*SUM(profit)/SUM(net_sales),2) margin_pct "
                                             "FROM fact_sales GROUP BY 1 ORDER BY MIN(discount_pct)")}
    on = lambda y: 100 * ch_d["Online"][y] / sum(v[y] for v in ch_d.values())

    abc = rows(conn, "SELECT abc_class, COUNT(*) n, ROUND(SUM(share_pct),1) share FROM mart_product_abc GROUP BY 1")
    A = next(r for r in abc if r["abc_class"] == "A")
    C = next(r for r in abc if r["abc_class"] == "C")
    n_prod = sum(r["n"] for r in abc)

    seg = {s["segment"]: s for s in rfm_summary}
    risk_n = seg.get("At Risk", {"customers": 0})["customers"] + seg.get("Hibernating", {"customers": 0})["customers"]
    q4 = conn.execute("SELECT ROUND(AVG(retention_pct),1) FROM mart_cohort_retention WHERE q_offset=4 AND cohort_size>=20").fetchone()[0]

    if g_last > 0 and m_last > m_prev:
        growth_rec = {"tag": "Growth", "title": "Growth is strong and increasingly profitable",
                      "obs": f"Net sales grew {g_last:.1f}% in {last}; profit margin moved from {m_prev:.1f}% to {m_last:.1f}%.",
                      "action": "Keep pricing discipline and scale volume; growth is not being bought with margin."}
    elif g_last > 0:
        growth_rec = {"tag": "Growth", "title": "Growth is coming at the expense of margin",
                      "obs": f"Net sales grew {g_last:.1f}% in {last}, but profit margin moved from {m_prev:.1f}% to {m_last:.1f}%.",
                      "action": "Review discounting and product mix; protect margin before scaling volume further."}
    else:
        growth_rec = {"tag": "Growth", "title": "Sales are shrinking",
                      "obs": f"Net sales changed {g_last:.1f}% in {last}; profit margin moved from {m_prev:.1f}% to {m_last:.1f}%.",
                      "action": "Diagnose by category, region and channel (see the Overview tab) and act on the weakest."}
    if on(last) >= on(prev):
        channel_rec = {"tag": "Channel", "title": "Online keeps gaining share",
                       "obs": f"Online share of net sales moved from {on(prev):.1f}% to {on(last):.1f}%.",
                       "action": "Keep funding online; use stores for high-ticket items where demos convert."}
    else:
        channel_rec = {"tag": "Channel", "title": "Online share is slipping",
                       "obs": f"Online share of net sales moved from {on(prev):.1f}% to {on(last):.1f}%.",
                       "action": "Check whether stores and partners are growing faster by design; review online conversion and acquisition cost."}
    pricing_title = "Cap deep discounts" if disc[">10%"]["margin_pct"] < disc["0%"]["margin_pct"] else "Deep discounts are not hurting margin"
    recs = [
        growth_rec,
        {"tag": "Pricing", "title": pricing_title,
         "obs": f"Lines discounted >10% earn a {disc['>10%']['margin_pct']:.1f}% margin vs {disc['0%']['margin_pct']:.1f}% with no discount.",
         "action": "Limit discounts to 10% outside clearance; A/B test festive promotions before rolling them out."},
        {"tag": "Portfolio", "title": f"Double down on {best_c}, rescue {worst_c}",
         "obs": f"{best_c} grew {cat_g[best_c]:.1f}% YoY while {worst_c} " +
                (f"fell {abs(cat_g[worst_c]):.1f}%." if cat_g[worst_c] < 0 else f"grew only {cat_g[worst_c]:.1f}%."),
         "action": f"Shift inventory and marketing towards {best_c}; bundle {worst_c} with high-growth products."},
        {"tag": "Geography", "title": f"Invest where momentum is: {best_r}",
         "obs": f"{best_r} grew {reg_g[best_r]:.1f}% YoY ({reg_share:.0f}% of sales) vs {worst_r} at {reg_g[worst_r]:.1f}%.",
         "action": f"Expand stock and local campaigns in {best_r}; diagnose what is holding back {worst_r}."},
        {"tag": "Seasonality", "title": "Plan inventory around the seasonal peak",
         "obs": f"{MONTHS[peak[0]]} and {MONTHS[peak[1]]} deliver {peak_share:.0f}% of {last} net sales.",
         "action": "Pre-build stock and staffing, and start campaigns 4-6 weeks before the peak."},
        channel_rec,
        {"tag": "Assortment", "title": "Focus the range: the Pareto tail is long",
         "obs": f"{A['n']} of {n_prod} products ({100 * A['n'] / n_prod:.0f}%) generate {A['share']:.0f}% of net sales; "
                f"the {C['n']} class-C products add only {C['share']:.1f}%.",
         "action": "Protect availability of class-A products; review, bundle or delist class-C items."},
        {"tag": "Customers", "title": "Win back lapsing customers",
         "obs": f"{risk_n} customers are At Risk or Hibernating; Champions ({seg['Champions']['customers']} customers) "
                f"drive {seg['Champions']['share']:.0f}% of lifetime revenue.",
         "action": "Run a win-back campaign for At Risk customers and a loyalty tier for Champions."},
    ]
    if q4 is not None:
        recs.append({"tag": "Retention", "title": "Customer retention needs attention",
                     "obs": f"On average {q4:.0f}% of an acquisition cohort still orders four quarters after its first purchase.",
                     "action": "Add a post-purchase journey and a loyalty programme aimed at quarters 2-4."})

    # ------------------------------------------------------------ insights.md
    md = [f"# Business Recommendations ({last} vs {prev})", "",
          "_Generated by `src/build_dashboard.py` directly from the warehouse; every number comes from SQL._", ""]
    for i, r in enumerate(recs, 1):
        md += [f"{i}. **{r['title']}** ({r['tag']})", f"   - Observation: {r['obs']}", f"   - Action: {r['action']}", ""]
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "insights.md").write_text("\n".join(md), encoding="utf-8")

    # ------------------------------------------------------------ small CSVs for Tableau
    EXPORTS.mkdir(parents=True, exist_ok=True)
    F = "FROM fact_sales f JOIN dim_date d ON d.date_key=f.date_key"
    write_csv("tableau_yearly.csv", yearly)
    write_csv("tableau_monthly.csv", rows(conn, f"SELECT d.year, d.month, ROUND(SUM(f.net_sales),0) net_sales {F} GROUP BY 1,2 ORDER BY 1,2"))
    write_csv("tableau_category.csv", rows(conn, f"SELECT p.category, d.year, ROUND(SUM(f.net_sales),0) net_sales, ROUND(SUM(f.profit),0) profit {F} JOIN dim_product p ON p.product_key=f.product_key GROUP BY 1,2 ORDER BY 1,2"))
    write_csv("tableau_region.csv", rows(conn, f"SELECT g.region, d.year, ROUND(SUM(f.net_sales),0) net_sales {F} JOIN dim_geography g ON g.geography_key=f.geography_key GROUP BY 1,2 ORDER BY 1,2"))
    write_csv("tableau_channel.csv", rows(conn, f"SELECT c.channel_name channel, d.year, ROUND(SUM(f.net_sales),0) net_sales {F} JOIN dim_channel c ON c.channel_key=f.channel_key GROUP BY 1,2 ORDER BY 1,2"))
    write_csv("tableau_discount.csv", list(disc.values()))
    write_csv("tableau_top_products.csv", rows(conn, f"SELECT p.product_name product, ROUND(SUM(CASE WHEN d.year={prev} THEN f.net_sales END),0) prev, ROUND(SUM(CASE WHEN d.year={last} THEN f.net_sales END),0) cur {F} JOIN dim_product p ON p.product_key=f.product_key GROUP BY 1 ORDER BY cur DESC LIMIT 10"))

    data = {"years": years, "cats": cats, "regions": regions, "channels": channels, "types": types,
            "products": products, "bands": ["No discount", "1-5%", "6-10%", ">10%"],
            "facts": facts, "rfm": rfm_summary, "rfm_grid": grid, "cohort": cohort, "dq": dq, "recs": recs,
            "months": MONTHS[1:], "repo": args.repo}
    payload = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*__DATA__*/null", payload)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    conn.close()
    print(f"[dashboard] {OUT}  ({OUT.stat().st_size // 1024} KB, {len(facts)} fact rows embedded)")
    print(f"[dashboard] {ROOT / 'docs' / 'insights.md'} + 7 tableau_*.csv in {EXPORTS}")


if __name__ == "__main__":
    main()
