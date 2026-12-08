# Resume, LinkedIn & Interview Guide

Everything below is true of this repository. Do not claim more than you built (see "Honesty rules" at the end).

## 1. Project title line (resume)

**Retail Sales Business Intelligence Platform** | SQL, Python, Tableau, Star Schema, ETL, GitHub Pages | [Live dashboard](https://YOUR_USERNAME.github.io/retail-sales-dwh/) | [GitHub](https://github.com/YOUR_USERNAME/retail-sales-dwh)

## 2. Resume bullets

### Version A: if you ALSO built the Tableau workbook (Part 14 of the master prompt)
- Wrote SQL ETL mappings to extract data from unstructured sources (CSV, JSON documents) into a staging area, cleaning 3 date formats, currency symbols and duplicates; 8,120 raw order lines reconciled to 7,879 loaded rows plus 241 logged rejects through an automated data-quality gate.
- Designed a star-schema data model (1 fact table, 5 dimensions with Unknown members) and built the same model in Tableau; added SQL BI marts (RFM segmentation, Pareto/ABC, cohort retention) using window functions.
- Built a Tableau dashboard and a hosted interactive web dashboard analysing year-on-year sales across category, region, channel and customer type; delivered 9 data-backed recommendations (e.g. capping discounts above 10%, which earn a 28.6% margin vs 41.2% undiscounted).

### Version B: if you did NOT build it in Tableau (the HTML dashboard only)
- Wrote SQL ETL mappings to load unstructured sources (CSV, JSON) into a staging area and clean them into a star schema (1 fact, 5 dimensions); an automated reconciliation gate and 12 unit tests guard 8,120 raw lines = 7,879 loaded + 241 logged rejects.
- Built SQL BI marts (RFM segmentation, Pareto/ABC product analysis, quarterly cohort retention, YoY with `LAG`) and an interactive dashboard with 5 filters, deployed on GitHub Pages with CI via GitHub Actions.
- Analysed year-on-year sales performance and drew 9 business recommendations from the data (e.g. 40% of products generate 82% of sales; 212 customers At Risk or Hibernating).

### One-line version (for tight resumes)
- Built an end-to-end BI project: SQL ETL into a star schema, RFM/Pareto/cohort marts, and an interactive YoY sales dashboard live on GitHub Pages, with tests and CI.

## 3. LinkedIn "Projects" description

Built an end-to-end business-intelligence project. Messy raw sales files (CSV and JSON, with inconsistent dates, currencies and duplicates) are loaded into a SQL staging area, cleaned and validated into a star-schema warehouse, and analysed with BI marts: year-on-year growth, RFM customer segmentation, Pareto/ABC product analysis and cohort retention. An interactive dashboard (filters, KPI cards, heatmaps) is hosted on GitHub Pages and ends in data-backed business recommendations. Every run reconciles raw rows to loaded plus rejected rows, and 12 automated tests run in CI. Data is synthetic and reproducible.

Skills to tag: SQL, Data Warehousing, ETL, Dimensional Modeling, Business Intelligence, Data Visualization, Tableau, Python, Data Quality, Customer Segmentation.

## 4. The 30-second pitch

"I built a small retail data warehouse end to end. Raw orders, products and customer JSON arrive messy, so I wrote SQL ETL mappings that land them in staging, clean and validate them, and log every rejected row instead of dropping it. That feeds a star schema, and on top of it I built BI marts for year-on-year growth, RFM customer segments, Pareto product analysis and cohort retention. The dashboard is live on GitHub Pages and ends with recommendations, for example that discounts over 10% cut margin from about 41% to 29%."

## 5. Two-minute walkthrough (what to click)

1. **Executive overview**: pick 2024, point at the KPI cards (net sales +31%, margin up 2 pts, discount rate), then filter Category = Electronics to show the numbers react.
2. **Products & pricing**: the Pareto chart ("16 of 45 products make 80% of sales"), then the discount-band margins.
3. **Customers**: RFM table (Champions vs At Risk and the suggested actions), then the cohort heatmap ("retention falls to about half after a year").
4. **Insights & data quality**: recommendations, then the reject table ("every defect I injected was caught and logged").
5. Open `sql/02_clean_staging.sql` or `sql/07_bi_marts.sql` if they want to see the SQL.

## 6. Interview questions and answers

**Why a staging area?**  Raw data is loaded unchanged as text so I can always trace and reproduce a result. Cleaning happens in a separate step, so bad data never corrupts the warehouse and I can audit every rejected row.

**What is the grain of the fact table?**  One row per order line. Choosing the grain first decides which questions the model can answer and prevents double counting.

**Why a star schema instead of one big table?**  Dimensions hold descriptive attributes once, joins are simple for BI tools, and facts stay small and additive. Surrogate keys isolate the warehouse from source-system key changes.

**What are Unknown members?**  A row with key -1 in each dimension, so a fact never loses data because a lookup failed. In this project the gate also asserts that no fact row actually points to an Unknown member.

**How did you handle duplicates and bad data?**  Duplicates are removed with `ROW_NUMBER()` over the business key (first order wins, latest customer profile wins). Invalid dates, quantities, unknown customers and corrupt JSON are written to `dq_rejects` with a reason. The pipeline fails if raw rows do not equal clean plus rejected rows.

**How is year-on-year calculated?**  In SQL with `LAG(net_sales)` over the year; in the dashboard as (selected year - previous year) / previous year, recomputed for whatever filters are active. In Tableau it is a `LOOKUP(SUM([Net Sales]), -1)` table calculation.

**Explain RFM.**  Recency (days since last order), Frequency (number of orders), Monetary (total spend). Each is scored 1-5 with `NTILE(5)`, and score combinations map to named segments. I made "Loyal" require recent activity, so lapsed heavy buyers land in "At Risk", which is the group worth a win-back campaign.

**What is a Pareto/ABC analysis used for?**  To see concentration: 40% of products produce 82% of sales. Class A products need availability protection, class C are candidates to bundle or delist.

**What does the cohort heatmap show and what is its caveat?**  Customers grouped by the quarter of their first order and the % still ordering later. The caveat is that legacy customers acquired before 2022 appear in the 2022-Q1 cohort because only 2022-2024 orders are in scope.

**Why discounts matter in your findings?**  Lines discounted above 10% earn about a 29% margin versus about 41% with no discount, while average units per order rise only about 11% (2.99 to 3.33), so the volume gain does not pay for the margin lost.

**How do you know the dashboard numbers are right?**  The dashboard is built from the warehouse, the build asserts totals reconcile (marts to fact, fact to clean rows), and unit tests check the identities (net = gross - discount, profit = net - cost, Pareto cumulative share is monotonic).

**What would you do with real data?**  Replace the generator with real extracts, move SQLite to PostgreSQL or a cloud warehouse, schedule the ETL, add slowly changing dimensions for customers, and add forecasting.

**Why is the data synthetic?**  So the project is shareable and reproducible. I injected realistic defects on purpose to prove the ETL handles them, and I label the data as synthetic everywhere.

## 7. Honesty rules (protect your credibility)

- The data is synthetic. Say so in the first minute. Interviewers respect it; being caught hiding it is fatal.
- Use Version A only if you actually built the Tableau workbook and can explain every sheet. Otherwise use Version B.
- Open the repo before the interview and re-read `sql/02_clean_staging.sql` and `sql/07_bi_marts.sql`; you must be able to explain every line you claim.
- If you extend the project, update the numbers in the bullets from `docs/insights.md` and the README so they match.
