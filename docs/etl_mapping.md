# ETL Mapping: Source to Staging to Clean to Star Schema

## Sources

| Source | Format | Landing table | Notes |
|---|---|---|---|
| `orders_raw.csv` | CSV (unstructured text, inconsistent formats) | `stg_orders_raw` | Loaded all-TEXT, untouched |
| `products_raw.csv` | CSV | `stg_products_raw` | Casing / whitespace / `$` problems |
| `customers_raw.jsonl` | JSON lines (semi-structured) | `stg_customers_raw(raw_json)` | One JSON doc per row; fields extracted in SQL with `json_extract` |

## Cleaning rules (`sql/02_clean_staging.sql`)

| Field | Raw problem | SQL rule |
|---|---|---|
| order_id / customer_id / product_id | spaces, lower-case | `UPPER(TRIM(x))` |
| order_date | `2023-01-15`, `15/01/2023`, `15-Jan-2023`, impossible dates (`31/02/2023`), `2099-01-01` | `GLOB` pattern detect, rebuild ISO string, validate with `date(x)=x`, range 2022-01-01..2024-12-31 |
| quantity | blank, `abc`, `0`, negative | numeric check, must be > 0 |
| unit_price | `$1,299.00`, `₹1,299`, `1299.00` | strip `$ , ₹`, numeric check, must be > 0 |
| discount_pct | blank, `10`, `10%` | strip `%`, blank = 0, store as fraction (0.10), must be 0 <= x < 1 |
| channel | `WEB`, `online `, `E-commerce`, `retail`, `In-Store ` | `LOWER(TRIM)` then CASE map to Online / Retail Store / Partner / Unknown |
| customer name/segment/city/state/region | mixed case, padding | trim + proper-case |
| customers | duplicate ids (later row wins), a corrupt JSON line | `ROW_NUMBER() ... ORDER BY rid DESC`; `json_valid()` filter, logged to rejects |
| products | duplicate ids | keep first |
| orders | duplicate order_id | keep first (`ROW_NUMBER`), others rejected |
| orders | customer / product not in dimensions | rejected as `unknown_customer` / `unknown_product` |

## Reject reasons logged in `dq_rejects`

`duplicate_order_id`, `invalid_date`, `date_out_of_range`, `invalid_quantity`, `invalid_price`, `invalid_discount`,
`unknown_customer`, `unknown_product`, `duplicate_superseded` (customers), `invalid_json`, `duplicate_product_id`.

Reconciliation enforced by `run_etl.py`: **raw rows = clean rows + rejected rows**, and `fact_sales` rows = clean order rows.

## Target mapping

| Target | Column | Source / derivation |
|---|---|---|
| fact_sales | order_id | stg_orders_clean.order_id |
| | date_key | `yyyymmdd` of order_date |
| | customer_key / product_key / geography_key / channel_key | surrogate-key lookup; `-1` if missing |
| | quantity, unit_price, discount_pct | stg_orders_clean |
| | unit_cost | dim_product.unit_cost |
| | gross_sales | quantity x unit_price |
| | discount_amount | gross_sales x discount_pct |
| | net_sales | gross_sales - discount_amount |
| | total_cost | quantity x unit_cost |
| | profit | net_sales - total_cost |
| dim_geography | city, state, region | DISTINCT from stg_customers_clean |
| dim_channel | channel_name | DISTINCT from stg_orders_clean |
| dim_date | all | recursive CTE calendar 2022-2024, incl. Indian fiscal year/quarter |

## BI marts (`sql/07_bi_marts.sql`)
Built from `fact_sales` and the dimensions after the star schema is loaded; see `docs/star_schema.md`.
`run_etl.py` reconciles each mart: RFM rows = distinct customers in the fact, Pareto net sales = fact net sales,
cohort sizes sum to distinct customers, cohort quarter-0 retention = 100%, monthly KPI mart = fact totals.
