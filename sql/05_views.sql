-- 05_views.sql
-- Denormalised view (the whole star joined) - handy for ad-hoc SQL and as a single-table
-- fallback source for Tableau Public.

DROP VIEW IF EXISTS v_sales_flat;
CREATE VIEW v_sales_flat AS
SELECT f.sales_key, f.order_id,
       d.full_date AS order_date, d.year, d.quarter, d.month, d.month_name, d.year_month,
       d.fiscal_year, d.fiscal_quarter, d.day_name, d.is_weekend,
       c.customer_id, c.customer_name, c.segment,
       g.city, g.state, g.region,
       p.product_id, p.product_name, p.category, p.sub_category,
       ch.channel_name AS channel,
       f.quantity, f.unit_price, f.unit_cost, f.discount_pct,
       f.gross_sales, f.discount_amount, f.net_sales, f.total_cost, f.profit
FROM fact_sales f
JOIN dim_date      d  ON d.date_key      = f.date_key
JOIN dim_customer  c  ON c.customer_key  = f.customer_key
JOIN dim_product   p  ON p.product_key   = f.product_key
JOIN dim_geography g  ON g.geography_key = f.geography_key
JOIN dim_channel   ch ON ch.channel_key  = f.channel_key;
