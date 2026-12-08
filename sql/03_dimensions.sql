-- 03_dimensions.sql
-- Star schema dimensions. Each has a surrogate key and an "Unknown" member (key = -1)
-- so facts never lose rows because of a missing dimension value.

-- ---------------------------------------------------------------- dim_date (calendar 2022-2024)
DROP TABLE IF EXISTS dim_date;
CREATE TABLE dim_date (
    date_key        INTEGER PRIMARY KEY,   -- yyyymmdd
    full_date       TEXT NOT NULL,
    year            INTEGER, quarter INTEGER, month INTEGER, month_name TEXT, year_month TEXT,
    day_of_month    INTEGER, day_of_week INTEGER, day_name TEXT, week_of_year INTEGER,
    is_weekend      INTEGER,
    fiscal_year     INTEGER,               -- Indian FY: Apr-Mar, FY2024 = Apr 2023 - Mar 2024
    fiscal_quarter  INTEGER
);

INSERT INTO dim_date
WITH RECURSIVE d(dt) AS (
    SELECT date('2022-01-01')
    UNION ALL
    SELECT date(dt, '+1 day') FROM d WHERE dt < '2024-12-31'
)
SELECT CAST(strftime('%Y%m%d', dt) AS INTEGER),
       dt,
       CAST(strftime('%Y', dt) AS INTEGER),
       (CAST(strftime('%m', dt) AS INTEGER) + 2) / 3,
       CAST(strftime('%m', dt) AS INTEGER),
       substr('JanFebMarAprMayJunJulAugSepOctNovDec', (CAST(strftime('%m', dt) AS INTEGER) - 1) * 3 + 1, 3),
       strftime('%Y-%m', dt),
       CAST(strftime('%d', dt) AS INTEGER),
       CAST(strftime('%w', dt) AS INTEGER),
       substr('SunMonTueWedThuFriSat', CAST(strftime('%w', dt) AS INTEGER) * 3 + 1, 3),
       CAST(strftime('%W', dt) AS INTEGER),
       CASE WHEN strftime('%w', dt) IN ('0', '6') THEN 1 ELSE 0 END,
       CAST(strftime('%Y', dt) AS INTEGER) + CASE WHEN CAST(strftime('%m', dt) AS INTEGER) >= 4 THEN 1 ELSE 0 END,
       ((CAST(strftime('%m', dt) AS INTEGER) + 8) % 12) / 3 + 1
FROM d;

-- ---------------------------------------------------------------- dim_customer
DROP TABLE IF EXISTS dim_customer;
CREATE TABLE dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    customer_id   TEXT NOT NULL,
    customer_name TEXT, email TEXT, segment TEXT, signup_date TEXT
);
INSERT INTO dim_customer VALUES (-1, 'UNKNOWN', 'Unknown', NULL, 'Unknown', NULL);
INSERT INTO dim_customer (customer_id, customer_name, email, segment, signup_date)
SELECT customer_id, customer_name, email, segment, signup_date
FROM stg_customers_clean ORDER BY customer_id;

-- ---------------------------------------------------------------- dim_product
DROP TABLE IF EXISTS dim_product;
CREATE TABLE dim_product (
    product_key   INTEGER PRIMARY KEY,
    product_id    TEXT NOT NULL,
    product_name  TEXT, category TEXT, sub_category TEXT, unit_cost REAL
);
INSERT INTO dim_product VALUES (-1, 'UNKNOWN', 'Unknown', 'Unknown', 'Unknown', NULL);
INSERT INTO dim_product (product_id, product_name, category, sub_category, unit_cost)
SELECT product_id, product_name, category, sub_category, unit_cost
FROM stg_products_clean ORDER BY product_id;

-- ---------------------------------------------------------------- dim_geography
DROP TABLE IF EXISTS dim_geography;
CREATE TABLE dim_geography (
    geography_key INTEGER PRIMARY KEY,
    city TEXT, state TEXT, region TEXT
);
INSERT INTO dim_geography VALUES (-1, 'Unknown', 'Unknown', 'Unknown');
INSERT INTO dim_geography (city, state, region)
SELECT DISTINCT city, state, region FROM stg_customers_clean ORDER BY region, state, city;

-- ---------------------------------------------------------------- dim_channel
DROP TABLE IF EXISTS dim_channel;
CREATE TABLE dim_channel (
    channel_key  INTEGER PRIMARY KEY,
    channel_name TEXT
);
INSERT INTO dim_channel VALUES (-1, 'Unknown');
INSERT INTO dim_channel (channel_name)
SELECT DISTINCT channel FROM stg_orders_clean WHERE channel <> 'Unknown' ORDER BY channel;
