-- 02_clean_staging.sql
-- Extract + clean from raw staging into typed, validated staging tables.
-- Cleaning rules (documented in docs/etl_mapping.md):
--   * TRIM / UPPER ids, proper-case text attributes
--   * parse 3 date formats -> ISO yyyy-mm-dd
--   * strip $ , and the rupee sign from prices; strip % from discounts
--   * de-duplicate on business keys (orders: first row wins, customers: last row wins)
--   * invalid rows are NOT silently dropped - they are logged to dq_rejects with a reason

DROP TABLE IF EXISTS dq_rejects;
CREATE TABLE dq_rejects (
    source_table TEXT,
    record_key   TEXT,
    reason       TEXT
);

-- ---------------------------------------------------------------- customers (JSON -> columns)
DROP TABLE IF EXISTS stg_customers_clean;
CREATE TABLE stg_customers_clean AS
WITH j AS (
    SELECT rowid AS rid,
           UPPER(TRIM(json_extract(raw_json, '$.customer_id'))) AS customer_id,
           TRIM(json_extract(raw_json, '$.name'))               AS name,
           LOWER(TRIM(json_extract(raw_json, '$.email')))       AS email,
           LOWER(TRIM(json_extract(raw_json, '$.segment')))     AS segment,
           LOWER(TRIM(json_extract(raw_json, '$.city')))        AS city,
           LOWER(TRIM(json_extract(raw_json, '$.state')))       AS state,
           LOWER(TRIM(json_extract(raw_json, '$.region')))      AS region,
           TRIM(json_extract(raw_json, '$.signup_date'))        AS signup_date
    FROM stg_customers_raw
    WHERE json_valid(raw_json)
),
r AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY rid DESC) AS rn
    FROM j
    WHERE customer_id IS NOT NULL AND customer_id <> ''
)
SELECT customer_id,
       CASE WHEN instr(name, ' ') > 0
            THEN upper(substr(name, 1, 1)) || lower(substr(name, 2, instr(name, ' ') - 2))
                 || ' ' || upper(substr(name, instr(name, ' ') + 1, 1)) || lower(substr(name, instr(name, ' ') + 2))
            ELSE COALESCE(upper(substr(name, 1, 1)) || lower(substr(name, 2)), 'Unknown')
       END AS customer_name,
       email,
       COALESCE(upper(substr(segment, 1, 1)) || substr(segment, 2), 'Unknown') AS segment,
       COALESCE(upper(substr(city,    1, 1)) || substr(city,    2), 'Unknown') AS city,
       COALESCE(upper(substr(state,   1, 1)) || substr(state,   2), 'Unknown') AS state,
       COALESCE(upper(substr(region,  1, 1)) || substr(region,  2), 'Unknown') AS region,
       signup_date
FROM r
WHERE rn = 1;

INSERT INTO dq_rejects
SELECT 'customers', customer_id, 'duplicate_superseded'
FROM (SELECT UPPER(TRIM(json_extract(raw_json, '$.customer_id'))) AS customer_id,
             ROW_NUMBER() OVER (PARTITION BY UPPER(TRIM(json_extract(raw_json, '$.customer_id')))
                                ORDER BY rowid DESC) AS rn
      FROM stg_customers_raw WHERE json_valid(raw_json))
WHERE rn > 1;

INSERT INTO dq_rejects
SELECT 'customers', substr(raw_json, 1, 40), 'invalid_json'
FROM stg_customers_raw WHERE NOT json_valid(raw_json);

-- ---------------------------------------------------------------- products
DROP TABLE IF EXISTS stg_products_clean;
CREATE TABLE stg_products_clean AS
WITH t AS (
    SELECT rowid AS rid,
           UPPER(TRIM(product_id))   AS product_id,
           TRIM(product_name)        AS product_name,
           LOWER(TRIM(category))     AS category,
           LOWER(TRIM(sub_category)) AS sub_category,
           REPLACE(REPLACE(REPLACE(TRIM(unit_cost), '$', ''), ',', ''), '₹', '') AS uc
    FROM stg_products_raw
),
r AS (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY product_id ORDER BY rid) AS rn FROM t
    WHERE product_id <> ''
)
SELECT product_id,
       product_name,
       upper(substr(category, 1, 1)) || substr(category, 2)         AS category,
       upper(substr(sub_category, 1, 1)) || substr(sub_category, 2) AS sub_category,
       CASE WHEN uc <> '' AND uc NOT GLOB '*[^0-9.]*' THEN CAST(uc AS REAL) END AS unit_cost
FROM r
WHERE rn = 1;

INSERT INTO dq_rejects
SELECT 'products', product_id, 'duplicate_product_id'
FROM (SELECT UPPER(TRIM(product_id)) AS product_id,
             ROW_NUMBER() OVER (PARTITION BY UPPER(TRIM(product_id)) ORDER BY rowid) AS rn
      FROM stg_products_raw)
WHERE rn > 1;

-- ---------------------------------------------------------------- orders: parse
DROP TABLE IF EXISTS stg_orders_parsed;
CREATE TABLE stg_orders_parsed AS
WITH t AS (
    SELECT rowid AS rid,
           TRIM(order_id)                AS order_id,
           TRIM(order_date)              AS d,
           UPPER(TRIM(customer_id))      AS customer_id,
           UPPER(TRIM(product_id))       AS product_id,
           TRIM(quantity)                AS q,
           REPLACE(REPLACE(REPLACE(TRIM(unit_price), '$', ''), ',', ''), '₹', '') AS up,
           REPLACE(TRIM(discount_pct), '%', '') AS dp,
           LOWER(TRIM(channel))          AS ch
    FROM stg_orders_raw
),
p AS (
    SELECT rid, order_id, customer_id, product_id,
           CASE
               WHEN d GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN d
               WHEN d GLOB '[0-9][0-9]/[0-9][0-9]/[0-9][0-9][0-9][0-9]'
                    THEN substr(d, 7, 4) || '-' || substr(d, 4, 2) || '-' || substr(d, 1, 2)
               WHEN d GLOB '[0-9][0-9]-[A-Za-z][A-Za-z][A-Za-z]-[0-9][0-9][0-9][0-9]'
                    THEN substr(d, 8, 4) || '-'
                         || printf('%02d', (instr('janfebmaraprmayjunjulaugsepoctnovdec', lower(substr(d, 4, 3))) + 2) / 3)
                         || '-' || substr(d, 1, 2)
           END AS order_date_s,
           CASE WHEN q <> '' AND q NOT GLOB '*[^0-9-]*' THEN CAST(q AS INTEGER) END AS quantity,
           CASE WHEN up <> '' AND up NOT GLOB '*[^0-9.]*' THEN CAST(up AS REAL) END AS unit_price,
           CASE WHEN dp = '' THEN 0.0
                WHEN dp NOT GLOB '*[^0-9.]*' THEN CAST(dp AS REAL) / 100.0 END AS discount_pct,
           CASE WHEN ch IN ('online', 'web', 'e-commerce') THEN 'Online'
                WHEN ch IN ('store', 'retail', 'in-store')  THEN 'Retail Store'
                WHEN ch = 'partner'                         THEN 'Partner'
                ELSE 'Unknown' END AS channel
    FROM t
)
SELECT rid, order_id, customer_id, product_id,
       CASE WHEN order_date_s IS NOT NULL AND date(order_date_s) = order_date_s THEN order_date_s END AS order_date,
       quantity, unit_price, discount_pct, channel,
       ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rid) AS rn
FROM p;

-- ---------------------------------------------------------------- orders: validate
DROP TABLE IF EXISTS stg_orders_validated;
CREATE TABLE stg_orders_validated AS
SELECT o.*,
       CASE
           WHEN o.rn > 1                                              THEN 'duplicate_order_id'
           WHEN o.order_date IS NULL                                  THEN 'invalid_date'
           WHEN o.order_date NOT BETWEEN '2022-01-01' AND '2024-12-31' THEN 'date_out_of_range'
           WHEN o.quantity IS NULL OR o.quantity <= 0                 THEN 'invalid_quantity'
           WHEN o.unit_price IS NULL OR o.unit_price <= 0             THEN 'invalid_price'
           WHEN o.discount_pct IS NULL OR o.discount_pct < 0 OR o.discount_pct >= 1 THEN 'invalid_discount'
           WHEN c.customer_id IS NULL                                 THEN 'unknown_customer'
           WHEN p.product_id IS NULL                                  THEN 'unknown_product'
       END AS reject_reason
FROM stg_orders_parsed o
LEFT JOIN stg_customers_clean c ON c.customer_id = o.customer_id
LEFT JOIN stg_products_clean  p ON p.product_id  = o.product_id;

INSERT INTO dq_rejects
SELECT 'orders', order_id, reject_reason FROM stg_orders_validated WHERE reject_reason IS NOT NULL;

DROP TABLE IF EXISTS stg_orders_clean;
CREATE TABLE stg_orders_clean AS
SELECT order_id, customer_id, product_id, order_date, quantity, unit_price, discount_pct, channel
FROM stg_orders_validated
WHERE reject_reason IS NULL;
