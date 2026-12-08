-- 04_fact_sales.sql
-- Fact table. Grain: ONE ROW PER ORDER LINE (order_id is unique in this source).
-- Measures: quantity, unit_price, unit_cost, discount_pct (non-additive),
--           gross_sales, discount_amount, net_sales, total_cost, profit (additive).

DROP TABLE IF EXISTS fact_sales;
CREATE TABLE fact_sales (
    sales_key        INTEGER PRIMARY KEY,
    order_id         TEXT NOT NULL,
    date_key         INTEGER NOT NULL REFERENCES dim_date(date_key),
    customer_key     INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    product_key      INTEGER NOT NULL REFERENCES dim_product(product_key),
    geography_key    INTEGER NOT NULL REFERENCES dim_geography(geography_key),
    channel_key      INTEGER NOT NULL REFERENCES dim_channel(channel_key),
    quantity         INTEGER NOT NULL,
    unit_price       REAL NOT NULL,
    unit_cost        REAL,
    discount_pct     REAL NOT NULL,
    gross_sales      REAL NOT NULL,
    discount_amount  REAL NOT NULL,
    net_sales        REAL NOT NULL,
    total_cost       REAL,
    profit           REAL
);

INSERT INTO fact_sales (order_id, date_key, customer_key, product_key, geography_key, channel_key,
                        quantity, unit_price, unit_cost, discount_pct,
                        gross_sales, discount_amount, net_sales, total_cost, profit)
SELECT o.order_id,
       CAST(strftime('%Y%m%d', o.order_date) AS INTEGER),
       COALESCE(dc.customer_key, -1),
       COALESCE(dp.product_key, -1),
       COALESCE(dg.geography_key, -1),
       COALESCE(dch.channel_key, -1),
       o.quantity,
       o.unit_price,
       dp.unit_cost,
       o.discount_pct,
       ROUND(o.quantity * o.unit_price, 2),
       ROUND(o.quantity * o.unit_price * o.discount_pct, 2),
       ROUND(o.quantity * o.unit_price * (1 - o.discount_pct), 2),
       ROUND(o.quantity * dp.unit_cost, 2),
       ROUND(o.quantity * o.unit_price * (1 - o.discount_pct) - o.quantity * dp.unit_cost, 2)
FROM stg_orders_clean o
LEFT JOIN stg_customers_clean sc ON sc.customer_id = o.customer_id
LEFT JOIN dim_customer  dc  ON dc.customer_id = o.customer_id
LEFT JOIN dim_product   dp  ON dp.product_id  = o.product_id
LEFT JOIN dim_geography dg  ON dg.city = sc.city AND dg.state = sc.state AND dg.region = sc.region
LEFT JOIN dim_channel   dch ON dch.channel_name = o.channel
ORDER BY o.order_date, o.order_id;

CREATE INDEX idx_fact_date     ON fact_sales(date_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);
CREATE INDEX idx_fact_product  ON fact_sales(product_key);
CREATE INDEX idx_fact_geo      ON fact_sales(geography_key);
CREATE INDEX idx_fact_channel  ON fact_sales(channel_key);
