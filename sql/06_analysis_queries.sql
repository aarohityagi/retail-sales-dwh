-- 06_analysis_queries.sql
-- Business questions answered in SQL (Tableau answers the same ones visually).
-- Run individually, e.g. in VS Code with the "SQLite Viewer"/"SQLite" extension, or via:
--   python src/run_etl.py --query 1

-- 1. Year-on-year sales, profit and orders
WITH y AS (
    SELECT d.year, SUM(f.net_sales) AS net_sales, SUM(f.profit) AS profit, COUNT(*) AS orders
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year
)
SELECT year,
       ROUND(net_sales, 0) AS net_sales,
       ROUND(100.0 * (net_sales - LAG(net_sales) OVER (ORDER BY year)) / LAG(net_sales) OVER (ORDER BY year), 2) AS sales_yoy_pct,
       ROUND(profit, 0) AS profit,
       ROUND(100.0 * profit / net_sales, 2) AS margin_pct,
       orders
FROM y ORDER BY year;

-- 2. YoY by category
WITH y AS (
    SELECT p.category, d.year, SUM(f.net_sales) AS net_sales, SUM(f.profit) AS profit
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_product p ON p.product_key = f.product_key
    GROUP BY p.category, d.year
)
SELECT category, year, ROUND(net_sales, 0) AS net_sales,
       ROUND(100.0 * (net_sales - LAG(net_sales) OVER (PARTITION BY category ORDER BY year))
             / LAG(net_sales) OVER (PARTITION BY category ORDER BY year), 2) AS yoy_pct,
       ROUND(100.0 * profit / net_sales, 2) AS margin_pct
FROM y ORDER BY category, year;

-- 3. YoY by region
WITH y AS (
    SELECT g.region, d.year, SUM(f.net_sales) AS net_sales
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_geography g ON g.geography_key = f.geography_key
    GROUP BY g.region, d.year
)
SELECT region, year, ROUND(net_sales, 0) AS net_sales,
       ROUND(100.0 * (net_sales - LAG(net_sales) OVER (PARTITION BY region ORDER BY year))
             / LAG(net_sales) OVER (PARTITION BY region ORDER BY year), 2) AS yoy_pct
FROM y ORDER BY region, year;

-- 4. Monthly sales with same-month-last-year comparison
WITH m AS (
    SELECT d.year, d.month, SUM(f.net_sales) AS net_sales
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year, d.month
)
SELECT year, month, ROUND(net_sales, 0) AS net_sales,
       ROUND(LAG(net_sales, 12) OVER (ORDER BY year, month), 0) AS same_month_last_year,
       ROUND(100.0 * (net_sales - LAG(net_sales, 12) OVER (ORDER BY year, month))
             / LAG(net_sales, 12) OVER (ORDER BY year, month), 2) AS yoy_pct
FROM m ORDER BY year, month;

-- 5. Top 10 products by 2024 sales, with growth vs 2023
WITH p AS (
    SELECT dp.product_name,
           SUM(CASE WHEN d.year = 2023 THEN f.net_sales END) AS s2023,
           SUM(CASE WHEN d.year = 2024 THEN f.net_sales END) AS s2024
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    JOIN dim_product dp ON dp.product_key = f.product_key
    GROUP BY dp.product_name
)
SELECT product_name, ROUND(s2023, 0) AS s2023, ROUND(s2024, 0) AS s2024,
       ROUND(100.0 * (s2024 - s2023) / s2023, 2) AS growth_pct
FROM p ORDER BY s2024 DESC LIMIT 10;

-- 6. Channel mix by year (% of net sales)
SELECT d.year, ch.channel_name,
       ROUND(SUM(f.net_sales), 0) AS net_sales,
       ROUND(100.0 * SUM(f.net_sales) / SUM(SUM(f.net_sales)) OVER (PARTITION BY d.year), 2) AS pct_of_year
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_channel ch ON ch.channel_key = f.channel_key
GROUP BY d.year, ch.channel_name ORDER BY d.year, net_sales DESC;

-- 7. Does discounting pay off? Margin by discount band
SELECT CASE WHEN discount_pct = 0 THEN '0%' WHEN discount_pct <= 0.05 THEN '1-5%'
            WHEN discount_pct <= 0.10 THEN '6-10%' ELSE '>10%' END AS discount_band,
       COUNT(*) AS lines, ROUND(AVG(quantity), 2) AS avg_qty,
       ROUND(SUM(net_sales), 0) AS net_sales, ROUND(100.0 * SUM(profit) / SUM(net_sales), 2) AS margin_pct
FROM fact_sales GROUP BY 1 ORDER BY MIN(discount_pct);
