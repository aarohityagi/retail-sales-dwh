-- 01_staging_schema.sql
-- Staging layer: raw landing tables. Everything is TEXT on purpose (no type coercion,
-- no cleaning here) so that the raw data is preserved exactly as received.

DROP TABLE IF EXISTS stg_orders_raw;
CREATE TABLE stg_orders_raw (
    order_id      TEXT,
    order_date    TEXT,
    customer_id   TEXT,
    product_id    TEXT,
    quantity      TEXT,
    unit_price    TEXT,
    discount_pct  TEXT,
    channel       TEXT
);

DROP TABLE IF EXISTS stg_products_raw;
CREATE TABLE stg_products_raw (
    product_id    TEXT,
    product_name  TEXT,
    category      TEXT,
    sub_category  TEXT,
    unit_cost     TEXT
);

-- Unstructured / semi-structured source: one raw JSON document per row.
DROP TABLE IF EXISTS stg_customers_raw;
CREATE TABLE stg_customers_raw (
    raw_json      TEXT
);
