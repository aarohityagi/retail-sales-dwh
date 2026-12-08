# Star Schema

**Business process:** retail sales. **Grain:** one row per order line in `fact_sales`.

```
dim_date(date_key PK) ───────────┐
dim_customer(customer_key PK) ───┤
dim_product(product_key PK) ─────┼──► fact_sales(sales_key PK, *_key FKs, measures)
dim_geography(geography_key PK) ─┤
dim_channel(channel_key PK) ─────┘
```

All dimensions have an **Unknown member** with key `-1`.

## fact_sales
| Column | Type | Additive? | Description |
|---|---|---|---|
| sales_key | INTEGER PK | n/a | surrogate key |
| order_id | TEXT | n/a | degenerate dimension |
| date_key, customer_key, product_key, geography_key, channel_key | INTEGER FK | n/a | dimension keys |
| quantity | INTEGER | yes | units sold |
| unit_price | REAL | no | selling price per unit |
| unit_cost | REAL | no | cost per unit |
| discount_pct | REAL | no | 0.10 = 10% |
| gross_sales | REAL | yes | quantity x unit_price |
| discount_amount | REAL | yes | gross_sales x discount_pct |
| net_sales | REAL | yes | gross_sales - discount_amount (**main KPI**) |
| total_cost | REAL | yes | quantity x unit_cost |
| profit | REAL | yes | net_sales - total_cost |

## dim_date
date_key (yyyymmdd), full_date, year, quarter, month, month_name, year_month, day_of_month, day_of_week, day_name,
week_of_year, is_weekend, fiscal_year (Apr-Mar; FY2024 = Apr 2023 to Mar 2024), fiscal_quarter.

## dim_customer
customer_key, customer_id (business key), customer_name, email, segment, signup_date.

## dim_product
product_key, product_id, product_name, category, sub_category, unit_cost.

## dim_geography
geography_key, city, state, region (customer location; hierarchy Region > State > City).

## dim_channel
channel_key, channel_name (Online, Retail Store, Partner).

## Design decisions
- Star (not snowflake): dimensions are denormalised for simple BI joins.
- Surrogate integer keys isolate the warehouse from source-key changes.
- Unknown members prevent fact rows being lost by inner joins.
- Only additive measures are summed in Tableau; ratios (margin, discount %) are always recomputed from sums.

## BI marts (semantic layer built on the star)
| Mart | Grain | Purpose |
|---|---|---|
| `mart_monthly_kpi` | one row per month | net sales, profit, margin, orders, active customers, AOV, 3-month average, YoY % |
| `mart_customer_rfm` | one row per customer | Recency (days), Frequency, Monetary, R/F/M scores 1-5 (`NTILE(5)`), named `rfm_segment` |
| `mart_product_abc` | one row per product | net sales, share %, cumulative share %, Pareto class A (first 80%), B (next 15%), C |
| `mart_cohort_retention` | cohort x quarter offset | customers grouped by quarter of first order; % still active N quarters later |

RFM segments: Champions (R>=4, F>=4), Loyal (F>=4, R>=3), At Risk (R<=2, F>=3, includes lapsed heavy buyers),
New / Promising (R>=4, F<=2), Hibernating (R<=2), Potential Loyalists (everyone else).
