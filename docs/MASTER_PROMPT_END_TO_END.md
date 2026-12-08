# Master Prompt: Build the Retail Sales BI Project End to End (in Parts)

This file lets you rebuild the whole project with any AI coding tool (Claude Code, Cursor, GitHub Copilot agent mode, Codex) and push it to GitHub with a **live, clickable dashboard** that recruiters can open.

## How to use it (read once)

1. Create an empty folder, open it in VS Code, open your AI tool in that folder.
2. Paste **PART 0** once. The AI replies `READY`.
3. Paste **one Part at a time**, in order. After each Part the AI must run the checks, show real output, and stop.
4. Move on only when the **Done when** checks pass. If something fails, paste the error and say: *"Fix this Part only. Do not change other Parts."*
5. **Fallback:** this repository's files are the answer key. Each Part names its reference files. If the AI cannot make a Part pass after 2 tries, copy those reference files in and continue.
6. Parts marked **[YOU]** are things only a human can do (GitHub website, Tableau). The AI must skip them.

Time: about 2-3 hours with an AI, plus 60-90 minutes for the optional Tableau part.

| Part | What gets built | Reference files |
|---|---|---|
| 0 | Context and rules (paste once) | n/a |
| 1 | Scaffold and repo hygiene | `.gitignore`, `.nojekyll`, `LICENSE`, `index.html` |
| 2 | Messy synthetic data generator | `src/generate_data.py` |
| 3 | Staging schema, loader, runner skeleton | `sql/01_staging_schema.sql`, `src/run_etl.py` |
| 4 | ETL mappings: cleaning and validation in SQL | `sql/02_clean_staging.sql` |
| 5 | Star schema: dimensions, fact, flat view | `sql/03_dimensions.sql`, `04_fact_sales.sql`, `05_views.sql` |
| 6 | Data-quality gate and CSV exports | `src/run_etl.py` |
| 7 | BI marts: monthly KPI, RFM, Pareto/ABC, cohorts | `sql/07_bi_marts.sql` |
| 8 | YoY analysis queries and `--query` runner | `sql/06_analysis_queries.sql` |
| 9 | Dashboard data builder (Python) | `src/build_dashboard.py` |
| 10 | Dashboard front end (6 sub-parts) | `src/dashboard_template.html` |
| 11 | Tests and CI | `tests/test_pipeline.py`, `.github/workflows/ci.yml` |
| 12 | README, docs, screenshots, resume notes | `README.md`, `docs/*` |
| 13 | **[YOU]** Publish on GitHub + enable the live dashboard | n/a |
| 14 | **[YOU]** Build it in Tableau (optional) | `docs/tableau_guide.md` |
| 15 | Final audit and zip | n/a |

---

## PART 0: Context and rules (paste first, once)

```text
You are a senior data engineer and BI analyst. We are building a portfolio project called `retail-sales-dwh` that proves these resume claims:
- Wrote SQL ETL mappings to extract data from unstructured sources into a staging area for cleaning, and designed a star-schema data model.
- Built a dashboard analysing year-on-year sales performance across key parameters and drew business recommendations.
The finished repo must be publishable on GitHub with a LIVE interactive dashboard on GitHub Pages, and must showcase business-intelligence analytics (YoY, RFM, Pareto/ABC, cohort retention), data quality and clean engineering.

STACK: Python 3.9+ using the STANDARD LIBRARY ONLY (no pip installs, no internet, no CDN links), SQLite (JSON1 functions and window functions), SQL, vanilla JavaScript + inline SVG for the dashboard, GitHub Actions for CI. Tableau is built by the human later; you cannot operate Tableau.

NON-NEGOTIABLE RULES
1. Do exactly ONE Part per message. After it, run the listed checks, show the REAL output, and STOP. Never start the next Part on your own.
2. Everything must run on Windows, macOS and Linux from the project root with `python src/run_etl.py` (use pathlib; no absolute paths).
3. No placeholders, no TODO, no "left as an exercise". Every file is complete and runnable.
4. All cleaning/transform logic lives in SQL files under `sql/`. Python only orchestrates, loads raw files UNCHANGED into staging, runs checks and exports.
5. Raw data is never modified. Bad rows are NEVER silently dropped: they are written to `dq_rejects(source_table, record_key, reason)`.
6. Data is synthetic and seeded (`random.Random(42)`) so every run is identical. Say "synthetic" honestly in README and dashboard.
7. Never invent numbers. Every figure shown anywhere (dashboard, README findings, insights) must come from SQL results. Any conclusion text must be conditional on the data (e.g. do not write "online share is growing" unless it is).
8. Dashboard is ONE self-contained HTML file: no external scripts, fonts, images or network calls.
9. After each Part print: files created/changed, the exact command run, and its real output.

FINAL PROJECT TREE (must match):
retail-sales-dwh/
  README.md  LICENSE  .gitignore  .nojekyll  index.html
  .github/workflows/ci.yml
  data/raw/ (orders_raw.csv, products_raw.csv, customers_raw.jsonl)   data/exports/ (all CSV exports)
  dashboard/index.html     docs/ (etl_mapping.md, star_schema.md, tableau_guide.md, insights.md, RESUME_AND_INTERVIEW.md, img/)
  scripts/set_github_user.py     sql/ (01..07)     src/ (generate_data.py, run_etl.py, build_dashboard.py, dashboard_template.html)
  tests/test_pipeline.py     tableau/ (retail_sales_yoy.twbx, screenshots/)   warehouse/ (retail_dw.db, git-ignored)

Reply only with: READY
```

---

## PART 1: Scaffold and repo hygiene

```text
PART 1. Create the folder tree from Part 0 (put a `.gitkeep` in empty folders: data/raw, data/exports, tableau/screenshots, docs/img).
Create:
- `.gitignore` ignoring `warehouse/*.db`, `__pycache__/`, `*.pyc`, `.venv/`, `.DS_Store`, `.vscode/`. Do NOT ignore `data/` or `dashboard/` (they must be committed so GitHub Pages can serve them).
- an empty `.nojekyll` file in the root.
- `LICENSE` (MIT).
- root `index.html` that redirects to `dashboard/index.html` using `<meta http-equiv="refresh" content="0; url=dashboard/index.html">` plus a fallback link (relative path, no leading slash).
- a one-paragraph `README.md` stub.
Stop after the checks.
```

**Done when:** `ls -a` (or `dir`) shows every folder/file above; `.gitignore` contains `warehouse/*.db` but not `data/`.

---

## PART 2: Messy synthetic data generator (`src/generate_data.py`)

```text
PART 2. Write `src/generate_data.py` with `main(out_dir="data/raw", seed=42, n_orders=8000, n_customers=600)`. Standard library only, deterministic (`random.Random(seed)`).

Produce three files:

1. `products_raw.csv` (columns: product_id, product_name, category, sub_category, unit_cost): 45 products = 5 categories (Electronics, Furniture, Appliances, Stationery, Accessories) x 3 sub-categories x 3 products, with realistic INR list prices (Electronics 2,999-99,999; Stationery 199-1,299). Single-word category and sub-category names. Unit cost = 55-70% of price. MESS: ids padded or lower-cased, category in lower/UPPER case, sub_category padded, unit_cost like `1234.50` or `$1,234.50`, 2 duplicate rows.

2. `customers_raw.jsonl` (ONE JSON object per line: customer_id `C0001`.., name, email, segment [Consumer/Corporate/Startup], city, state, region, signup_date): 600 customers over 10 Indian cities with single-word names across 4 regions (North, South, East, West). MESS: random casing/padding, ~3% ids like " c0012 ", 5% duplicate customers appearing again with a changed segment (the LATER row must win), plus exactly ONE corrupt line `{this is not valid json`.
   CUSTOMER LIFECYCLE (important for cohort/RFM realism): 40% are legacy customers who signed up before 2022; the rest sign up gradually through 2024 (ramping up). ~70% eventually churn after an exponential lifetime (mean ~500 days); 30% never churn. Each customer has a lognormal purchase propensity (heavy buyers vs occasional).

3. `orders_raw.csv` (columns: order_id, order_date, customer_id, product_id, quantity, unit_price, discount_pct, channel): ~8,000 order lines for 2022-01-01..2024-12-31 (shuffled). The order date is chosen first (yearly growth weights 1.00/1.18/1.30 and seasonality peaking Oct-Nov), THEN a customer is chosen among customers whose signup <= date <= churn date, weighted by propensity. Business signals: Electronics grows in share while Stationery shrinks, 4%/yr price creep, deeper discounts in Oct-Nov, cheap items sold in higher quantities.
   MESS: dates in 3 formats (`2023-01-15`, `15/01/2023`, `15-Jan-2023`), prices as `1299.00`, `1,299.00`, `$1,299.00`, `₹1,299`, discounts as `10`, `10%` or blank, channel variants (Online, online , WEB, E-commerce, Store, retail, In-Store , Partner, partner ), ~1.5% exact duplicate rows, ~0.5% unknown customer `C9999`, ~0.3% bad quantity (-1, 0, abc, blank), ~0.2% date `2099-01-01`, ~0.2% impossible date `31/02/2023`, ~3% padded/lower-case ids.
Print the row counts. Stop after the checks.
```

**Done when:** `python src/generate_data.py` prints about 8,100 orders / 47 products / ~630 customer docs; running it twice gives byte-identical files (compare hashes); you can see all three date formats and the corrupt JSON line.

---

## PART 3: Staging schema, loader and runner skeleton

```text
PART 3.
(a) `sql/01_staging_schema.sql`: DROP TABLE IF EXISTS + CREATE TABLE for `stg_orders_raw` (8 TEXT columns matching the CSV), `stg_products_raw` (5 TEXT columns), `stg_customers_raw(raw_json TEXT)`. EVERY column TEXT, zero cleaning.
(b) `src/run_etl.py`: constants ROOT/RAW/EXPORTS/DB_PATH(`warehouse/retail_dw.db`)/SQL_DIR; helper `run_script(conn, name)` using `executescript` that prints `[sql] <file> OK`; `load_raw(conn)` that loads the three files into staging UNCHANGED (`csv.reader` for CSVs; for JSONL insert each raw line as text) and prints row counts; `main()` that: parses `--regen` (force regenerate raw data) and `--query N`; generates raw data if missing; deletes and recreates the DB; verifies JSON1 works (`SELECT json_valid('{}')`) with a clear error message if not; runs 01 and the loader. (Leave later SQL files and checks for later Parts.)
Stop after the checks.
```

**Done when:** `python src/run_etl.py` prints `[load] stg_orders_raw: ~8120 rows`, products 47, customers ~631 (equal to the number of lines in each raw file).

---

## PART 4: ETL mappings, cleaning and validation (`sql/02_clean_staging.sql`)

```text
PART 4. Write `sql/02_clean_staging.sql` (SQLite). It reads ONLY from the stg_*_raw tables. Create `dq_rejects(source_table TEXT, record_key TEXT, reason TEXT)` first, then in this order:

1. `stg_customers_clean`: keep only rows with `json_valid(raw_json)`; extract every field with `json_extract`; `UPPER(TRIM(customer_id))`; lower-case email; proper-case name, segment, city, state, region (first letter upper, rest lower; names may have one space); keep ONE row per customer_id using `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY rowid DESC)` so the LATER duplicate wins. Log `duplicate_superseded` and `invalid_json` rejects.
2. `stg_products_clean`: trim ids (upper), names; proper-case category/sub_category; parse unit_cost by stripping `$ , ₹` and validating numeric with `NOT GLOB '*[^0-9.]*'`; keep the FIRST duplicate; log `duplicate_product_id`.
3. `stg_orders_parsed`: trim/upper ids; parse order_date from 3 formats using GLOB patterns into ISO `yyyy-mm-dd` (month names via `instr('janfebmaraprmayjunjulaugsepoctnovdec', lower(substr(...)))`), then keep it only if `date(x)=x` (rejects impossible dates); clean unit_price (strip `$ , ₹`, numeric check); discount_pct strip `%`, blank=0, store as a FRACTION (10 -> 0.10); quantity numeric check (integer); map channel with CASE on lower(trim()) to exactly `Online`, `Retail Store`, `Partner` (else `Unknown`); add `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY rowid)` as rn.
4. `stg_orders_validated`: one `reject_reason` per row using CASE in this priority order: `duplicate_order_id` (rn>1), `invalid_date`, `date_out_of_range` (outside 2022-01-01..2024-12-31), `invalid_quantity` (null or <=0), `invalid_price` (null or <=0), `invalid_discount` (null, <0 or >=1), `unknown_customer` (no match in stg_customers_clean), `unknown_product`.
5. Insert every reject into `dq_rejects`; build `stg_orders_clean` = validated rows with NO reject reason (columns: order_id, customer_id, product_id, order_date, quantity, unit_price, discount_pct, channel).
Add `02_clean_staging.sql` to run_etl.py and print a reconciliation line. Stop after the checks.
```

**Done when:** `raw orders = clean orders + order rejects` exactly; `SELECT reason, COUNT(*) FROM dq_rejects GROUP BY 1` shows all of: duplicate_order_id, invalid_date, date_out_of_range, invalid_quantity, unknown_customer, invalid_json, duplicate_superseded, duplicate_product_id; `SELECT DISTINCT channel FROM stg_orders_clean` returns exactly Online, Retail Store, Partner.

---

## PART 5: Star schema (dimensions, fact, flat view)

```text
PART 5.
(a) `sql/03_dimensions.sql`. Every dimension has an integer surrogate PK and an UNKNOWN member with key -1 inserted first:
- `dim_date`: calendar 2022-01-01..2024-12-31 via a recursive CTE (1,096 rows): date_key (yyyymmdd int), full_date, year, quarter, month, month_name, year_month, day_of_month, day_of_week, day_name, week_of_year, is_weekend, fiscal_year (Indian FY, April-March; FY = calendar year + 1 for months >= 4), fiscal_quarter.
- `dim_customer` (customer_key, customer_id, customer_name, email, segment, signup_date), `dim_product` (product_key, product_id, product_name, category, sub_category, unit_cost), `dim_geography` (geography_key, city, state, region; DISTINCT from the customers), `dim_channel` (channel_key, channel_name).
(b) `sql/04_fact_sales.sql`: `fact_sales` at the grain ONE ROW PER ORDER LINE with FKs to all 5 dimensions (LEFT JOIN + `COALESCE(key,-1)`), columns: sales_key PK, order_id, 5 keys, quantity, unit_price, unit_cost, discount_pct, gross_sales (=qty*price), discount_amount (=gross*discount_pct), net_sales (=gross-discount), total_cost (=qty*unit_cost), profit (=net-total_cost), all money rounded to 2 dp. Add an index on every FK column.
(c) `sql/05_views.sql`: view `v_sales_flat` joining the whole star with friendly column names (order_date, year, quarter, month, month_name, fiscal_year, customer_name, segment, city, state, region, product_name, category, sub_category, channel, and all measures).
Add 03, 04, 05 to run_etl.py. Stop after the checks.
```

**Done when:** `dim_date` has 1,096 rows; every dimension has a `-1` row; `fact_sales` rows = `stg_orders_clean` rows; zero orphan keys; zero fact rows on `-1` keys; `net_sales = gross_sales - discount_amount` within 0.02.

---

## PART 6: Data-quality gate and CSV exports

```text
PART 6. In `src/run_etl.py` add `checks(conn)` which prints a summary and calls `sys.exit(1)` with a clear message if ANY fails: raw orders = clean + rejected; fact rows = clean rows; no duplicate order_id in fact; zero orphan keys for each dimension; `net_sales = gross - discount` and `profit = net - cost` identities (tolerance 0.02); zero fact rows pointing to customer_key -1 or product_key -1. Print the reject summary (`GROUP BY source_table, reason`).
Add `export(conn)` writing, with a header row, UTF-8 and `newline=""`, one CSV per table into `data/exports/`: fact_sales, dim_date, dim_customer, dim_product, dim_geography, dim_channel, dq_rejects, and `sales_flat.csv` from the view. (Marts get added to the export list in Part 7.)
Call checks then export at the end of `main()`. Stop after the checks.
```

**Done when:** the run ends with `[check] all data-quality checks passed`; deliberately break one thing (for example delete a row from `dim_product` in a scratch copy) and prove the gate exits non-zero; then restore.

---

## PART 7: BI marts (`sql/07_bi_marts.sql`)

```text
PART 7. Write `sql/07_bi_marts.sql` creating four tables FROM the star schema:

1. `mart_monthly_kpi` (year, month, year_month, net_sales, profit, margin_pct, orders, active_customers, avg_order_value, net_sales_3m_avg via `AVG() OVER (ORDER BY year, month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)`, net_sales_yoy_pct via `LAG(net_sales,12)`).
2. `mart_customer_rfm`: per customer (exclude key -1): last_order_date, recency_days (days from the DAY AFTER the last order in the data), frequency (order lines), monetary (sum net_sales); r_score, f_score, m_score = `NTILE(5)` (recency scored by `ORDER BY julianday(last_order_date)` so older = lower; 5 = best); `rfm_segment` by CASE in EXACTLY this order: Champions (r>=4 AND f>=4); Loyal (f>=4 AND r>=3); New / Promising (r>=4 AND f<=2); At Risk (r<=2 AND f>=3); Hibernating (r<=2); else Potential Loyalists. Also expose customer_type (the customer's Consumer/Corporate/Startup segment).
3. `mart_product_abc`: per product: net_sales, profit, margin_pct, share_pct, cum_share_pct (running `SUM() OVER (ORDER BY net_sales DESC ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)`), sales_rank, abc_class: A if the cumulative share BEFORE this product is < 80, B if < 95, else C.
4. `mart_cohort_retention`: quarterly cohorts by quarter of each customer's FIRST order (quarter index = year*4+quarter-1; label like `2023-Q2`); columns cohort, cohort_size, q_offset, active_customers, retention_pct (q_offset 0 = 100).
Add 07 to run_etl.py (after 05), add the four marts to the export list, and add these reconciliation checks to `checks()`: RFM rows = distinct customers in fact; ABC rows = distinct products in fact and ABC net_sales sum = fact net_sales; cohort sizes sum = distinct customers and every q_offset 0 row is 100; monthly KPI net_sales sum = fact net_sales. Stop after the checks.
```

**Done when:** gate still passes; RFM shows at least 5 distinct segments; cohort retention for the first cohort decays from 100% towards roughly 30-40%; ABC has class A, B and C rows.

---

## PART 8: Year-on-year analysis queries and `--query`

```text
PART 8. Write `sql/06_analysis_queries.sql` with 7 numbered queries, each preceded by a comment line `-- N. Title`, using window functions: (1) yearly net sales, YoY %, profit, margin %, orders; (2) YoY by category; (3) YoY by region; (4) monthly net sales vs same month last year using `LAG(x,12)`; (5) top 10 products latest year vs previous with growth %; (6) channel mix % by year using `SUM(SUM(...)) OVER (PARTITION BY year)`; (7) margin by discount band (0%, 1-5%, 6-10%, >10%) with average quantity.
In run_etl.py implement `--query N`: split the file with a regex on lines matching `^-- \d+\. `, execute query N against the existing DB and print the title, header and rows (do not rebuild the DB).
Stop after the checks.
```

**Done when:** `python src/run_etl.py --query 1` ... `--query 7` all print rows; query 1 yearly net sales equals `SELECT year, SUM(net_sales) FROM fact_sales JOIN dim_date USING(date_key) GROUP BY year`.

---

## PART 9: Dashboard data builder (`src/build_dashboard.py`)

```text
PART 9. Write `src/build_dashboard.py` (standard library only; `--repo URL` optional argument). It exits with the message `warehouse/retail_dw.db not found. Run: python src/run_etl.py` if the DB is missing. It reads the warehouse and writes:

A. `dashboard/index.html` = the contents of `src/dashboard_template.html` with the literal text `/*__DATA__*/null` replaced by `json.dumps(data, separators=(",",":"))` (replace `</` with `<\/` for safety). The `data` object must contain:
 - years, cats, regions, channels, types (customer segments), products (list of {name, cat}), bands = ["No discount","1-5%","6-10%",">10%"], months (Jan..Dec), repo.
 - facts: a list of arrays at the grain (year, month, product_index, region_index, channel_index, type_index, discount_band_index, net, profit, gross, qty, orders) from fact_sales joined to dim_date/dim_geography/dim_channel/dim_customer, GROUP BY those 7 keys (≈7,500 rows). All dashboard filtering happens client-side from this.
 - rfm: per segment summary {segment, customers, revenue, share (% of total), avg_recency, avg_orders, action} in the order Champions, Loyal, Potential Loyalists, New / Promising, At Risk, Hibernating, with a one-sentence suggested action each; rfm_grid: 5x5 customer counts [R-1][F-1].
 - cohort: list of {cohort, size, ret: [retention % by offset]}.
 - dq: {raw, clean, fact, rejected, rejects: [{source, reason, n}]}.
 - recs: 9 recommendations {tag, title, obs, action}, ALL numbers computed from SQL for the latest year vs previous year: growth+margin, discounts (>10% band margin vs 0%), best vs worst category by YoY, best vs worst region by YoY (include its share of sales), top-2 seasonal months and their share of sales, online share change, Pareto (how many products make 80%, class-C share), RFM (customers At Risk+Hibernating, Champions revenue share), cohort retention at quarter 4 (average over cohorts with size>=20). Titles and actions MUST be conditional on the data (for example if online share fell the title must say it is slipping; if a category fell, say "fell X%" not "grew only -X%"; if growth is positive but margin fell, say growth is costing margin).
B. `docs/insights.md`: the same recommendations as a numbered Markdown list.
C. Small CSVs in `data/exports/`: tableau_yearly, tableau_monthly, tableau_category, tableau_region, tableau_channel, tableau_discount, tableau_top_products.
Print the HTML size and what was written. (The template is built in Part 10; for now create a placeholder `src/dashboard_template.html` containing only `<script>const D=/*__DATA__*/null;document.title="ok"</script>` so you can test.) Stop after the checks.
```

**Done when:** `python src/build_dashboard.py` succeeds; `docs/insights.md` has 9 items and every number matches a SQL query you run by hand (check two); the 7 `tableau_*.csv` files exist and are non-empty.

---

## PART 10: Dashboard front end (`src/dashboard_template.html`)

One self-contained HTML file with `<style>` and `<script>`, no external resources. Paste sub-parts **10A to 10F one at a time**. After each, run `python src/build_dashboard.py` and open `dashboard/index.html`.

**Design rules for every sub-part (the AI must follow them):** light and dark mode via CSS variables and `prefers-color-scheme`; one blue accent, years shown as light-to-dark blue; selected year highlighted; system font stack; 16px side gutter; no horizontal page scroll at 390px wide; SVG text colours set with `element.style.fill` (a stylesheet rule on `svg text` overrides the `fill` attribute); tooltips through a single `data-tip` attribute and one global tooltip element; Indian number format with ₹, lakh (L) and crore (Cr).

### 10A. Shell, theme, tabs and filters

```text
PART 10A. Replace the placeholder template with the page shell: header (title "Retail Sales BI Dashboard", subtitle, a badge "Synthetic data · SQL star schema · ETL with data-quality gate"); 4 tabs (Executive overview, Products & pricing, Customers, Insights & data quality) using buttons with role="tab" and aria-selected; a sticky filter bar with selects Year, Category, Region, Channel, Customer type and a Reset button (hidden on the Insights tab); empty containers for every chart; footer "Synthetic data generated for portfolio purposes." plus a link to `D.repo` when it is set; the `const D=/*__DATA__*/null;` line; JS helpers (`inr()` lakh/crore formatter, `pc()` percent change returning null when the base is 0, `chip()` green/red delta pill with an invert option, `sum()`), a `state` object {year (default latest), cat, reg, ch, typ}, a `base()` function that returns the fact rows matching the four non-year filters, and the global tooltip. Wire the selects and Reset to a `renderAll()` function (empty for now).
```
**Done when:** page loads with no console errors, tabs switch, filters populate from the data.

### 10B. Executive overview tab

```text
PART 10B. Implement on the Overview tab, all computed from `base()` and the selected year:
1) six KPI cards: Net sales (selected year) with YoY chip, Profit with YoY, Profit margin with change in percentage points, Orders with YoY, Average order value with YoY, Discount rate ((gross-net)/gross) with change in points where an INCREASE is shown red. For the first year (no prior year) show "n/a".
2) "Net sales by year" SVG bar chart (all years under the current filters, selected year in the accent colour, value label and "+x.x% YoY" label above each bar).
3) "Monthly net sales" SVG line chart, one line per year (selected year thick and accent coloured), gridlines, y-axis labels, hover tooltips on points, legend.
4) Three ranked bar lists (HTML, not SVG) for Category, Region and Channel: selected-year net sales bar, value text and YoY chip, sorted descending, hiding zero rows.
Show "No data for this selection" if a filter combination is empty.
```
**Done when:** changing any filter updates every number; selecting Year=2022 shows n/a deltas; there are no console errors.

### 10C. Products and pricing tab

```text
PART 10C. Implement on the Products tab (selected year, filters applied):
1) A Pareto chart (SVG): products ranked by net sales as bars coloured by class (A = first 80% of cumulative sales: the class is A when the cumulative share BEFORE the product is < 80%, B < 95%, else C), a cumulative-share line on a right-hand 0-100% axis, a dashed red 80% line labelled "80% of sales" at the right edge, hover tooltip per bar (rank, product, net sales, share, cumulative share, class), legend. Hint text above: "N of M products (x%) generate 80% of <year> net sales".
2) Top 10 products table: rank, product, category, net sales, share, YoY chip, margin %, class badge.
3) "Does discounting pay off?" ranked list of margin % by discount band with the band's share of sales.
4) "Biggest decliners" table: up to 5 products with the steepest YoY drop (only negative changes; otherwise show "No declining products for this selection").
```
**Done when:** with no filters the Pareto hint matches the number of class-A rows in `mart_product_abc` for the same year; narrowing filters to a tiny segment does not break the page.

### 10D. Customers tab

```text
PART 10D. Implement on the Customers tab: a note that RFM and cohorts use the full history and ignore filters; (1) RFM segment table from D.rfm (segment, customers, lifetime revenue, % of revenue, average days since last order, average orders, suggested action); (2) Recency x Frequency 5x5 heatmap from D.rfm_grid (R5 at the top, F1..F5 across, cell shade proportional to count, readable text colour on dark cells, tooltip "Recency r, Frequency f: n customers"); (3) a Customer-type ranked list that DOES follow the filters (net sales, YoY chip); (4) the cohort retention heatmap as an HTML table (rows = cohorts with size, columns Q0..Q11, shade proportional to retention %, triangle shape because newer cohorts have fewer quarters, tooltip per cell) with a caption explaining that 2022-Q1 also contains legacy customers.
```
**Done when:** RFM customer counts add up to the number of customers in `mart_customer_rfm`; the heatmap is a clean triangle.

### 10E. Insights and data-quality tab

```text
PART 10E. Implement on the Insights tab: (1) the 9 recommendations as cards (small uppercase tag, bold title, observation, "Action:" line); (2) a Data quality card: three big numbers (raw order lines, loaded to fact, rejected) and a table of rejects by source and reason with row counts, plus the sentence "Reconciliation enforced on every run: raw rows = clean rows + rejected rows."; (3) a "How this was built" card with pill labels (Raw CSV + JSON, SQL staging, Cleaning & validation, Star schema, BI marts, Dashboard) and two sentences describing the pipeline.
```
**Done when:** the reject table equals the output of `SELECT source_table, reason, COUNT(*) FROM dq_rejects GROUP BY 1,2`.

### 10F. Visual QA with a real browser

```text
PART 10F. Test the dashboard in a headless browser if Playwright/Chromium is available (otherwise tell me exactly what to look at). Script: open dashboard/index.html at 1280x900; capture console and page errors; click each tab and take a full-page screenshot; change every filter (Year 2023, Category Electronics, Region South, Channel Partner, Customer type Startup) and confirm KPI text changes and no errors; set the viewport to 390x800 and assert document.documentElement.scrollWidth <= 390; emulate dark mode and screenshot one tab. Then LOOK at the screenshots and fix: overlapping labels, unreadable text on coloured cells, clipped chips, anything wrapping badly. Save final screenshots of the four tabs to `docs/img/overview.png`, `products.png`, `customers.png`, `insights.png`. Report every issue found and fixed.
```
**Done when:** zero console errors, no horizontal scroll at 390px, all four screenshots saved and visually clean.

---

## PART 11: Tests and CI

```text
PART 11.
(a) `tests/test_pipeline.py` using `unittest`: in `setUpClass` run `src/run_etl.py` and `src/build_dashboard.py` with `subprocess` (assert return code 0) and open the DB. Tests: raw = clean + rejected orders; every injected defect reason appears in dq_rejects (duplicate_order_id, invalid_date, date_out_of_range, invalid_quantity, unknown_customer, invalid_json, duplicate_superseded); channels are exactly Online/Retail Store/Partner; fact order_id unique; no orphans and no -1 keys in the fact; net = gross - discount and profit = net - cost; dim_date has 1,096 rows; monthly mart total = fact total and has 36 rows; RFM covers all customers with scores in 1..5 and >= 5 segments; Pareto cumulative share is monotonic, max ~100 and class A share >= 80; cohort q_offset 0 = 100 and sizes sum to distinct customers; dashboard HTML is > 20 KB, has no `cdn.` or external `http://` URLs and no leftover `__DATA__`.
(b) `.github/workflows/ci.yml`: on push and pull_request; ubuntu-latest; actions/checkout@v4; actions/setup-python@v5 (3.11); steps: `python src/run_etl.py`, `python src/build_dashboard.py`, `python -m unittest discover -s tests -v`.
```

**Done when:** `python -m unittest discover -s tests -v` shows 12 tests OK.

---

## PART 12: README, docs, screenshots and resume notes

```text
PART 12. Write:
- `README.md`: title; badges (CI, SQL, BI, Python, Tableau-ready) and a LIVE DASHBOARD link using the placeholder `YOUR_USERNAME` in exactly these two forms: `https://YOUR_USERNAME.github.io/retail-sales-dwh/` and the CI badge URL `https://github.com/YOUR_USERNAME/retail-sales-dwh/actions/workflows/ci.yml`; hero screenshot (docs/img/overview.png); one-paragraph summary with an honest "synthetic data" note; a table "What this project demonstrates" (skill -> file); a Mermaid architecture flowchart (raw -> staging -> clean (+dq_rejects) -> star schema -> BI marts -> dashboard, and CSV -> Tableau) and a Mermaid erDiagram of the star; a dashboard tour with the four screenshots; "Key findings" copied from docs/insights.md with the real numbers; quick start (clone, run_etl, build_dashboard, unittest, open dashboard/index.html, `--query N`); repo layout; data-quality section with real counts; BI methods (YoY, RFM, Pareto/ABC, cohorts); Tableau section; limitations (synthetic data, SQLite portability, RFM/cohorts ignore filters, legacy customers in 2022-Q1); license.
- `docs/etl_mapping.md` (sources, every cleaning rule, every reject reason, target formulas), `docs/star_schema.md` (grain, column dictionary, additive vs non-additive, marts, RFM segment rules, design decisions), `docs/tableau_guide.md` (see Part 14).
- `docs/RESUME_AND_INTERVIEW.md`: truthful resume bullets in two versions (with and without Tableau) using the REAL counts, a LinkedIn description, a 30-second pitch, a 2-minute walkthrough, 12 interview Q&As and an honesty-rules section.
- `scripts/set_github_user.py <username>`: replaces `YOUR_USERNAME` in README.md and docs/*.md and re-runs `src/build_dashboard.py --repo https://github.com/<username>/retail-sales-dwh`.
Every command, file path and number in these docs must exist or be reproducible. Check each one.
```

**Done when:** every path and command in the README works; no number in the README disagrees with `docs/insights.md`.

---

## PART 13: [YOU] Publish on GitHub and turn the dashboard live

The AI cannot do this part. Follow it exactly.

1. **Create the repo.** Go to github.com, click **+ → New repository**. Name: `retail-sales-dwh`. Visibility: **Public** (free GitHub Pages needs a public repo). Leave "Add a README", `.gitignore` and license **unticked**. Click **Create repository**.
2. **Personalise the project.** In the VS Code terminal, in the project folder (use `py` instead of `python` on some Windows setups):
   ```bash
   python scripts/set_github_user.py YOUR_GITHUB_USERNAME
   python -m unittest discover -s tests
   ```
3. **Push.**
   ```bash
   git init
   git add .
   git commit -m "Retail sales BI: SQL ETL, star schema, BI marts, interactive dashboard"
   git branch -M main
   git remote add origin https://github.com/YOUR_GITHUB_USERNAME/retail-sales-dwh.git
   git push -u origin main
   ```
   If Git asks for a password, use a Personal Access Token (GitHub → Settings → Developer settings → Tokens), or sign in through the VS Code GitHub prompt.
4. **Enable the live dashboard.** Repo → **Settings → Pages**. Under **Build and deployment**, set **Source = Deploy from a branch**, **Branch = main**, folder **/(root)**, click **Save**. Wait 1-2 minutes and refresh. GitHub shows your URL: `https://YOUR_GITHUB_USERNAME.github.io/retail-sales-dwh/`. Open it: the dashboard must appear.
5. **Polish the repo page.** Click the gear next to **About**: add the description *"SQL ETL, star-schema warehouse and interactive BI dashboard (YoY, RFM, Pareto, cohorts)"*, tick **Use your GitHub Pages website**, add topics: `business-intelligence`, `sql`, `etl`, `star-schema`, `data-warehouse`, `dashboard`, `data-analytics`, `tableau`. Pin the repository on your profile.
6. **Check CI.** Click the **Actions** tab: the "CI" run should be green. If it is red, open it, copy the error and paste it to the AI.
7. **Put the live link on your resume** and in the README (already done by step 2).

**Done when:** the Pages URL shows the dashboard, the CI badge in the README is green, and the repo About box shows the website link.

---

## PART 14: [YOU] Build it in Tableau (optional but it makes the resume claim fully true)

The AI cannot operate Tableau. First ask the AI to write the guide:

```text
PART 14 (AI part). Write `docs/tableau_guide.md`: a click-by-click guide for a beginner using Tableau Public. Sections: (0) a 20-minute FAST PATH that connects to the small `data/exports/tableau_*.csv` files and drags fields onto sheets; (1) the star-schema data model: connect `fact_sales.csv`, add the five `dim_*.csv`, a table of the five relationships on the `*_key` fields, set year/quarter/month as dimensions, hide the key fields, and screenshot the Data Source tab to `tableau/screenshots/01_data_model.png`; (2) calculated fields with exact formulas: Latest Year `{ FIXED : MAX([Year]) }`, Sales CY, Sales PY, YoY Growth %, Profit Margin, Avg Discount, and a LOOKUP table calculation; (3) eight worksheets (KPI cards, yearly trend, monthly lines by year, category YoY, region, channel mix 100% stacked, discount vs margin, top 10 products) saying exactly which field goes on Rows, Columns, Color and Filters; (4) three extra sheets from `mart_customer_rfm.csv`, `mart_product_abc.csv` (Pareto with dual axis) and `mart_cohort_retention.csv` (heatmap); (5) dashboard layout, filters, Use-as-Filter actions, a text box for the recommendations from docs/insights.md; (6) saving as `.twbx`, exporting an image, publishing to Tableau Public. Every field name in the guide must exist in the exported CSV headers; verify this with a script.
```

Then **[YOU]**:
1. Install **Tableau Public** (free, public.tableau.com) and sign in.
2. Follow `docs/tableau_guide.md`: first the **data model** (screenshot it), then the calculated fields, then the sheets, then the dashboard.
3. **File → Save As** `tableau/retail_sales_yoy.twbx`; **Dashboard → Export Image** to `tableau/screenshots/dashboard.png`; optionally **Save to Tableau Public** and paste the link into the README's Tableau section.
4. Commit and push: `git add . && git commit -m "Add Tableau workbook and screenshots" && git push`.
5. If you skipped Tableau, use **Version B** resume bullets in `docs/RESUME_AND_INTERVIEW.md`. Only use Version A if this part is done.

---

## PART 15: Final audit and zip

```text
PART 15. Final audit from a clean state. (1) Delete `warehouse/`, `data/exports/*` (keep .gitkeep), `dashboard/` and `docs/insights.md`. (2) Run `python src/run_etl.py`, `python src/build_dashboard.py`, `python -m unittest discover -s tests -v`; all must pass. (3) Confirm these exist: dashboard/index.html, docs/insights.md, 7 tableau_*.csv, the 4 mart CSVs, docs/img/*.png. (4) Confirm `git status` would NOT track any `.db` file and that `data/`, `dashboard/`, `docs/`, `sql/`, `src/`, `tests/`, `.github/`, `index.html`, `.nojekyll` WILL be committed. (5) Search all docs for the strings `TODO`, `TBD`, `lorem` and for any number in README that disagrees with docs/insights.md; fix them. (6) Open dashboard/index.html in a headless browser and confirm zero console errors on every tab. (7) Create `retail-sales-dwh.zip` excluding `warehouse/*.db`, `__pycache__` and `.git`; print its file list. Report PASS or FAIL for each of the 7 checks with real output.
```

**Done when:** all 7 checks report PASS.

---

## Troubleshooting (paste the error to the AI with the Part number)

| Symptom | Likely cause and fix |
|---|---|
| `no such function: json_extract` | Old Python build without JSON1. Install Python 3.9+ from python.org. |
| `no such table` | Run `python src/run_etl.py` first, or Part ordering was skipped. |
| Dashboard is blank | Open browser DevTools (F12) → Console and paste the first red error. |
| Chart text looks grey / unreadable | SVG text colour must be set with `element.style.fill`, not the `fill` attribute. |
| Pages URL shows 404 | Pages source must be `main` + `/(root)`; wait 2 minutes; check the root `index.html` was pushed. |
| Pages shows the README instead of the dashboard | The root `index.html` is missing, or `.nojekyll` was not pushed. |
| CI red but local passes | CI starts from a clean checkout: check `data/raw/` and `docs/` folders were committed, and that no test depends on a pre-existing `warehouse/` file. |
| `git push` rejected | You ticked "Add a README" when creating the repo. Run `git pull origin main --allow-unrelated-histories`, resolve, then push. |
