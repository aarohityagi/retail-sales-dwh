-- 07_bi_marts.sql
-- Business-intelligence marts built ON TOP of the star schema (the "semantic layer").
-- Each mart answers one business question and feeds the dashboard.
--   mart_monthly_kpi       : monthly KPIs with YoY, 3-month rolling average, AOV
--   mart_customer_rfm      : RFM scoring (Recency / Frequency / Monetary) + named segments
--   mart_product_abc       : Pareto / ABC classification of products by net sales
--   mart_cohort_retention  : quarterly customer-acquisition cohorts and retention %

-- ------------------------------------------------------------------ monthly KPIs
DROP TABLE IF EXISTS mart_monthly_kpi;
CREATE TABLE mart_monthly_kpi AS
WITH m AS (
    SELECT d.year, d.month, d.year_month,
           SUM(f.net_sales) AS net_sales, SUM(f.profit) AS profit,
           COUNT(*) AS orders, COUNT(DISTINCT f.customer_key) AS active_customers
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year, d.month, d.year_month
)
SELECT year, month, year_month,
       ROUND(net_sales, 2) AS net_sales,
       ROUND(profit, 2) AS profit,
       ROUND(100.0 * profit / net_sales, 2) AS margin_pct,
       orders, active_customers,
       ROUND(net_sales / orders, 2) AS avg_order_value,
       ROUND(AVG(net_sales) OVER (ORDER BY year, month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS net_sales_3m_avg,
       ROUND(100.0 * (net_sales - LAG(net_sales, 12) OVER (ORDER BY year, month))
             / LAG(net_sales, 12) OVER (ORDER BY year, month), 2) AS net_sales_yoy_pct
FROM m;

-- ------------------------------------------------------------------ RFM segmentation
-- Reference date = day after the last order in the data (so Recency is "days since last order").
-- NTILE(5) scores each metric 1 (worst) to 5 (best).
DROP TABLE IF EXISTS mart_customer_rfm;
CREATE TABLE mart_customer_rfm AS
WITH ref AS (
    SELECT date(MAX(d.full_date), '+1 day') AS ref_date
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
),
base AS (
    SELECT c.customer_key, c.customer_id, c.customer_name, c.segment AS customer_type,
           MAX(d.full_date) AS last_order_date,
           COUNT(*)         AS frequency,
           ROUND(SUM(f.net_sales), 2) AS monetary
    FROM fact_sales f
    JOIN dim_date d     ON d.date_key = f.date_key
    JOIN dim_customer c ON c.customer_key = f.customer_key
    WHERE f.customer_key <> -1
    GROUP BY c.customer_key, c.customer_id, c.customer_name, c.segment
),
scored AS (
    SELECT b.*,
           CAST(julianday((SELECT ref_date FROM ref)) - julianday(b.last_order_date) AS INTEGER) AS recency_days,
           NTILE(5) OVER (ORDER BY julianday(b.last_order_date)) AS r_score,   -- older last order = lower score
           NTILE(5) OVER (ORDER BY b.frequency)                  AS f_score,
           NTILE(5) OVER (ORDER BY b.monetary)                   AS m_score
    FROM base b
)
SELECT customer_key, customer_id, customer_name, customer_type,
       last_order_date, recency_days, frequency, monetary,
       r_score, f_score, m_score,
       CASE
           WHEN r_score >= 4 AND f_score >= 4 THEN 'Champions'
           WHEN f_score >= 4 AND r_score >= 3 THEN 'Loyal'          -- frequent AND still recent
           WHEN r_score >= 4 AND f_score <= 2 THEN 'New / Promising'
           WHEN r_score <= 2 AND f_score >= 3 THEN 'At Risk'         -- includes lapsed heavy buyers
           WHEN r_score <= 2                  THEN 'Hibernating'
           ELSE 'Potential Loyalists'
       END AS rfm_segment
FROM scored;

-- ------------------------------------------------------------------ Pareto / ABC
-- A = products that make up the first 80% of net sales, B = next 15%, C = last 5%.
DROP TABLE IF EXISTS mart_product_abc;
CREATE TABLE mart_product_abc AS
WITH p AS (
    SELECT dp.product_key, dp.product_name, dp.category,
           SUM(f.net_sales) AS net_sales, SUM(f.profit) AS profit
    FROM fact_sales f JOIN dim_product dp ON dp.product_key = f.product_key
    WHERE f.product_key <> -1
    GROUP BY dp.product_key, dp.product_name, dp.category
),
c AS (
    SELECT p.*,
           SUM(net_sales) OVER (ORDER BY net_sales DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum_sales,
           SUM(net_sales) OVER () AS total_sales,
           RANK() OVER (ORDER BY net_sales DESC) AS sales_rank
    FROM p
)
SELECT product_key, product_name, category, sales_rank,
       ROUND(net_sales, 2) AS net_sales, ROUND(profit, 2) AS profit,
       ROUND(100.0 * profit / net_sales, 2) AS margin_pct,
       ROUND(100.0 * net_sales / total_sales, 2) AS share_pct,
       ROUND(100.0 * cum_sales / total_sales, 2) AS cum_share_pct,
       CASE WHEN 100.0 * (cum_sales - net_sales) / total_sales < 80 THEN 'A'
            WHEN 100.0 * (cum_sales - net_sales) / total_sales < 95 THEN 'B'
            ELSE 'C' END AS abc_class
FROM c;

-- ------------------------------------------------------------------ Cohort retention (quarterly)
-- Cohort = quarter of a customer's FIRST order in the data. Retention = % of that cohort
-- that ordered again q_offset quarters later. (q_offset 0 is always 100%.)
-- Note: the "first order" of legacy customers is their first order inside the 2022-2024 window.
DROP TABLE IF EXISTS mart_cohort_retention;
CREATE TABLE mart_cohort_retention AS
WITH act AS (
    SELECT DISTINCT f.customer_key, d.year * 4 + d.quarter - 1 AS qi
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.date_key
    WHERE f.customer_key <> -1
),
first AS (SELECT customer_key, MIN(qi) AS first_qi FROM act GROUP BY customer_key),
size AS (SELECT first_qi, COUNT(*) AS cohort_size FROM first GROUP BY first_qi),
ret AS (
    SELECT fi.first_qi, a.qi - fi.first_qi AS q_offset, COUNT(DISTINCT a.customer_key) AS active_customers
    FROM act a JOIN first fi ON fi.customer_key = a.customer_key
    GROUP BY fi.first_qi, a.qi - fi.first_qi
)
SELECT (r.first_qi / 4) || '-Q' || (r.first_qi % 4 + 1) AS cohort,
       s.cohort_size, r.q_offset, r.active_customers,
       ROUND(100.0 * r.active_customers / s.cohort_size, 1) AS retention_pct
FROM ret r JOIN size s ON s.first_qi = r.first_qi
ORDER BY r.first_qi, r.q_offset;
