# Tableau Build Guide: YoY Sales Performance Dashboard

Tool: **Tableau Desktop** or free **Tableau Public** (https://public.tableau.com). Time: ~60-90 minutes.
First run `python src/run_etl.py` and `python src/build_dashboard.py` so `data/exports/` is filled.

**Fast path (about 20 minutes):** connect to the small `data/exports/tableau_*.csv` files instead of the full star schema
(`tableau_yearly`, `tableau_monthly`, `tableau_category`, `tableau_region`, `tableau_channel`, `tableau_discount`, `tableau_top_products`)
and drag fields straight onto sheets. For the full **star-schema data model in Tableau** (recommended for your portfolio), follow Step 1.

## Step 1. Build the star-schema data model in Tableau
1. Connect to Data > **Text file** > pick `data/exports/fact_sales.csv`.
2. On the Data Source canvas, drag in `dim_date.csv`, `dim_customer.csv`, `dim_product.csv`, `dim_geography.csv`, `dim_channel.csv`.
3. Tableau creates **relationships** (noodles). Set each one explicitly (click the noodle):

| Fact field | Dimension field |
|---|---|
| date_key | dim_date.date_key |
| customer_key | dim_customer.customer_key |
| product_key | dim_product.product_key |
| geography_key | dim_geography.geography_key |
| channel_key | dim_channel.channel_key |

4. Check types: `full_date` = Date; `year`, `quarter`, `month` = Dimension (blue, not green measures; right-click > Convert to Dimension).
   `net_sales`, `gross_sales`, `profit`, `quantity` = Measures. Hide all `*_key` fields (right-click > Hide).
5. Rename fields to friendly names (Net Sales, Order Date, Category...).
6. Screenshot the Data Source tab: this is your **star-schema data model evidence** for the repo (`tableau/screenshots/01_data_model.png`).

> Fallback if relationships misbehave: connect only to `sales_flat.csv` (already joined).

## Step 2. Calculated fields (Analysis > Create Calculated Field)

```text
Latest Year   =  { FIXED : MAX([Year]) }
Sales CY      =  SUM(IF [Year] = [Latest Year]     THEN [Net Sales] END)
Sales PY      =  SUM(IF [Year] = [Latest Year] - 1 THEN [Net Sales] END)
YoY Growth %  =  ([Sales CY] - [Sales PY]) / [Sales PY]
Profit Margin =  SUM([Profit]) / SUM([Net Sales])
Avg Discount  =  SUM([Discount Amount]) / SUM([Gross Sales])
YoY % (table calc)  =  (SUM([Net Sales]) - LOOKUP(SUM([Net Sales]), -1)) / ABS(LOOKUP(SUM([Net Sales]), -1))
YoY Color     =  IF [YoY Growth %] >= 0 THEN "Growth" ELSE "Decline" END
```
Format `YoY Growth %`, `Profit Margin`, `Avg Discount` as percentage (1 decimal).

## Step 3. Worksheets
| # | Sheet name | How to build |
|---|---|---|
| 1 | KPI Cards | Four sheets or one text sheet: `Sales CY`, `YoY Growth %`, `Profit Margin`, Orders (CNT of Order ID). Add up/down arrow shape for YoY. |
| 2 | Yearly Trend | Columns: Year; Rows: SUM(Net Sales); label with SUM(Net Sales) and the YoY % table calc (Compute using: Table (across)). |
| 3 | Monthly YoY | Columns: Month (name, discrete); Rows: SUM(Net Sales); Color: Year. Line chart, one line per year = seasonal comparison. |
| 4 | Category YoY | Rows: Category; Columns: SUM(Net Sales) with Color = Year (clustered bars) or a bar of `YoY Growth %`, color by `YoY Color`. |
| 5 | Region Map/Bar | Rows: Region (or State filled map: Tableau recognises Indian states); Color: `YoY Growth %`. |
| 6 | Channel Mix | 100% stacked bar: Columns Year, Rows SUM(Net Sales) as Percent of Total (Quick table calc, compute along Pane/Down); Color: Channel. |
| 7 | Discount vs Margin | Scatter: Columns `Avg Discount`, Rows `Profit Margin`, Detail: Category, Sub-Category; Size: Net Sales. Add trend line. |
| 8 | Top Products | Rows: Product Name (Top 10 by Net Sales filter on Year = latest); Columns: SUM(Net Sales) + `YoY Growth %` as color. |

## Step 4. Dashboard (1200 x 800 px, "Automatic" or Fixed)
Layout (top to bottom):
1. Title + subtitle ("Year-on-Year Sales Performance, 2022-2024")
2. Row of KPI cards (sheet 1)
3. Yearly Trend (left) + Monthly YoY (right)
4. Category YoY (left) + Region (middle) + Channel Mix (right)
5. Discount vs Margin + Top Products
6. **Recommendations text box** (see below)

Interactivity: add **filters** (Year, Category, Region, Segment) shown "Apply to Worksheets > All Using This Data Source";
enable **Use as Filter** on Category and Region sheets; add a **highlight action** from Region to Monthly YoY.

## Step 5. Business recommendations
Use the auto-generated, data-backed recommendations in `docs/insights.md` (they are rebuilt from the warehouse on every run,
so the numbers always match your data). Paste them into a Tableau text box on the dashboard.
Template for any extra insight you add yourself: `Observation (number) > Why it matters > Action > Expected impact`.

> The data is synthetic. In an interview, say: "the pipeline and analysis method are real; the numbers are simulated."

## Extra sheets from the BI marts (optional, impressive)
The ETL also exports the BI marts as CSV. Connect to them for three extra sheets:
| Sheet | File | How |
|---|---|---|
| Customer segments (RFM) | `mart_customer_rfm.csv` | Rows: `rfm_segment`; Columns: COUNTD(`customer_id`); Color: SUM(`monetary`) |
| Pareto / ABC | `mart_product_abc.csv` | Columns: `product_name` sorted by `net_sales`; Rows: SUM(`net_sales`) bars + `cum_share_pct` as a dual-axis line; Color: `abc_class` |
| Cohort retention heatmap | `mart_cohort_retention.csv` | Rows: `cohort`; Columns: `q_offset`; Color: `retention_pct`; mark type Square |

## Step 6. Save, export, publish
1. File > Save As > `tableau/retail_sales_yoy.twbx` (packaged workbook includes the CSVs).
2. Export screenshots: Dashboard > Export Image to `tableau/screenshots/dashboard.png`.
3. Optional: Server > Tableau Public > Save to Tableau Public; paste the URL in `README.md`.
4. Commit: `git add tableau && git commit -m "Add Tableau workbook and screenshots" && git push`.
