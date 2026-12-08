# Retail Sales Business Intelligence: SQL ETL, Star Schema & Interactive Dashboard

[![CI](https://github.com/YOUR_USERNAME/retail-sales-dwh/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/retail-sales-dwh/actions/workflows/ci.yml)
![SQL](https://img.shields.io/badge/SQL-ETL%20%26%20star%20schema-blue)
![BI](https://img.shields.io/badge/BI-YoY%20%7C%20RFM%20%7C%20Pareto%20%7C%20Cohorts-success)
![Python](https://img.shields.io/badge/Python-stdlib%20only-informational)
![Tableau](https://img.shields.io/badge/Tableau-ready-orange)

**[Open the live dashboard](https://YOUR_USERNAME.github.io/retail-sales-dwh/)** (interactive, no install needed)

![Executive overview](docs/img/overview.png)

An end-to-end analytics project: messy raw files go through **SQL ETL mappings** into a **staging area**, are cleaned and
validated into a **star-schema data warehouse**, then analysed with a layer of **BI marts** (year-on-year, RFM customer
segmentation, Pareto/ABC product analysis, cohort retention) and presented in an **interactive dashboard** that ends in
data-backed **business recommendations**.

> The data is **synthetic** (seeded, reproducible). The pipeline, SQL and analysis methods are real; the numbers are simulated.

## What this project demonstrates

| Skill | Where to look |
|---|---|
| SQL ETL from unstructured sources into staging | `sql/01_staging_schema.sql`, `sql/02_clean_staging.sql` (3 date formats, currency symbols, JSON documents, duplicates) |
| Data quality engineering | `dq_rejects` audit table, automated reconciliation gate in `src/run_etl.py`, 12 unit tests |
| Dimensional modelling (star schema) | `sql/03_dimensions.sql`, `sql/04_fact_sales.sql`, `docs/star_schema.md` |
| Advanced SQL (window functions, CTEs) | `sql/06_analysis_queries.sql`, `sql/07_bi_marts.sql` (`LAG`, `NTILE`, running totals, cohorts) |
| BI analytics | YoY growth, margin and discount analysis, RFM, Pareto/ABC, cohort retention |
| Dashboard design | `dashboard/index.html`: 4 tabs, 5 filters, KPI cards with YoY deltas, light/dark mode, responsive |
| Business storytelling | `docs/insights.md`: recommendations generated from the data, each with observation and action |
| Engineering practice | CI on GitHub Actions, tests, one-command rebuild, no external dependencies |
| Tableau | `docs/tableau_guide.md` + Tableau-ready CSVs for the star schema and each BI mart |

## Architecture

```mermaid
flowchart LR
    A[orders_raw.csv<br/>products_raw.csv<br/>customers_raw.jsonl] --> B[(Staging<br/>stg_*_raw, all TEXT)]
    B --> C[SQL cleaning and validation<br/>stg_*_clean]
    C --> R[dq_rejects<br/>audit log]
    C --> D[(Star schema<br/>fact_sales + 5 dims)]
    D --> E[BI marts<br/>RFM, Pareto, Cohorts, KPIs]
    D --> F[CSV exports]
    E --> G[Interactive dashboard<br/>GitHub Pages]
    F --> H[Tableau]
```

### Star schema

```mermaid
erDiagram
    fact_sales }o--|| dim_date : date_key
    fact_sales }o--|| dim_customer : customer_key
    fact_sales }o--|| dim_product : product_key
    fact_sales }o--|| dim_geography : geography_key
    fact_sales }o--|| dim_channel : channel_key
    fact_sales {
        int sales_key PK
        text order_id
        int quantity
        real net_sales
        real profit
    }
```

Grain: one row per order line. Measures: `quantity, unit_price, unit_cost, discount_pct, gross_sales, discount_amount,
net_sales, total_cost, profit`. Every dimension has an Unknown member (`-1`). Full dictionary: `docs/star_schema.md`.

## Dashboard tour

| Executive overview | Products & pricing |
|---|---|
| KPI cards with YoY deltas, yearly and monthly trends, category / region / channel growth | Pareto chart (class A/B/C), top 10 products, biggest decliners, margin by discount band |
| ![overview](docs/img/overview.png) | ![products](docs/img/products.png) |

| Customers | Insights & data quality |
|---|---|
| RFM segments with suggested actions, R x F grid, cohort retention heatmap | Nine data-backed recommendations, ETL reject summary |
| ![customers](docs/img/customers.png) | ![insights](docs/img/insights.png) |

## Key findings (seed 42 dataset, 2024 vs 2023)

- Net sales grew **31.3%** while profit margin rose from **38.0% to 40.4%**: growth is not being bought with discounts.
- Lines discounted **above 10% earn a 28.6% margin vs 41.2%** at no discount, so deep discounts destroy margin.
- **Electronics grew 50.3%**; **Stationery fell 19.7%**.
- **18 of 45 products (40%) generate 82% of net sales** (Pareto class A); the 16 class-C products add only 4.8%.
- **Champions (118 customers) drive 54% of lifetime revenue**; 212 customers are At Risk or Hibernating.
- Only **about half of each acquisition cohort** still orders four quarters after the first purchase.

All findings are regenerated into `docs/insights.md` from the warehouse by `src/build_dashboard.py`.

## Quick start

Requirements: Python 3.9+ (standard library only, no `pip install`).

```bash
git clone https://github.com/YOUR_USERNAME/retail-sales-dwh.git
cd retail-sales-dwh
python src/run_etl.py            # raw data -> staging -> star schema -> BI marts -> CSV exports (with quality gate)
python src/build_dashboard.py    # builds dashboard/index.html + docs/insights.md + Tableau CSVs
python -m unittest discover -s tests -v   # 12 tests
```

Then open `dashboard/index.html` in a browser. Try the SQL directly: `python src/run_etl.py --query 1` (queries 1-7).
Browse the database with the VS Code "SQLite Viewer" extension: open `warehouse/retail_dw.db`.

## Repository layout

```
src/        generate_data.py (messy raw data) | run_etl.py (pipeline + quality gate) | build_dashboard.py + dashboard_template.html
sql/        01 staging | 02 cleaning (ETL mappings) | 03 dimensions | 04 fact | 05 view | 06 YoY analysis | 07 BI marts
data/raw/   messy source files          data/exports/  clean star-schema, mart and Tableau CSVs
dashboard/  index.html (the live app)   docs/          ETL mapping, schema, Tableau guide, insights, resume notes, build prompt
tests/      12 unit tests               .github/       CI workflow
```

## Data quality

Raw order lines: **8,120** -> loaded to the fact table: **7,879** -> rejected and logged with a reason: **241**.
Rejects include duplicate orders, impossible or out-of-range dates, invalid quantities, unknown customers, invalid JSON.
The pipeline **fails** if raw rows != clean + rejected rows, if any fact row has an orphan or Unknown key, if a measure identity
breaks, or if any BI mart does not reconcile to the fact table. See `docs/etl_mapping.md`.

## BI methods

- **Year-on-year**: `LAG()` in SQL, recomputed client-side for any filter combination in the dashboard.
- **RFM**: Recency, Frequency, Monetary scored 1-5 with `NTILE(5)`, grouped into six named segments, each with a suggested action.
- **Pareto / ABC**: running share of net sales; class A is the first 80%, B the next 15%, C the last 5%.
- **Cohort retention**: customers grouped by the quarter of their first order; % still ordering N quarters later.

## Tableau

The dashboard is built in plain HTML/JS so anyone can open it. The same star schema and marts are exported as CSV and
`docs/tableau_guide.md` is a click-by-click guide to build the model and dashboard in Tableau (including a 20-minute fast path).
After building it, save the workbook to `tableau/retail_sales_yoy.twbx`, add screenshots to `tableau/screenshots/`,
and link your Tableau Public dashboard here: _add link_.

## Limitations

- Synthetic data: findings illustrate the method, not a real business.
- SQLite is used for zero-setup portability; the SQL is standard apart from a few functions
  (`strftime`, `instr`, `printf`, `json_extract`, `julianday`) that map to equivalents in PostgreSQL, MySQL and SQL Server.
- RFM and cohorts describe the full 2022-2024 history and do not respond to dashboard filters (stated on the Customers tab).
- Legacy customers (acquired before 2022) appear in the 2022-Q1 cohort because only 2022-2024 orders are in scope.

## License

MIT
