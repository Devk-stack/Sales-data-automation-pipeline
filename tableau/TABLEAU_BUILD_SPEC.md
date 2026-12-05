# Tableau build spec (Sales data automation)

The extracts in this folder are tidy, one-row-per-grain CSVs ready for Tableau. **A finished workbook (.twbx) is not included**: it has to be built in Tableau Desktop or Tableau Public. This spec lists exactly what to build.

## Data sources (Connect > Text file)
| File | Grain | Use |
|---|---|---|
| `monthly_kpis.csv` | month | headline trend |
| `channel_trend.csv` | month x channel | margin by channel |
| `discount_bands.csv` | discount band | discount vs margin |
| `customer_pareto.csv` | customer | concentration |
| `segment_channel.csv` | segment x channel | prior vs last-12-month margin |
| `region_category_month.csv` | month x region x category x segment | slicing and maps |

## Calculated fields
- `Month (date)`: `DATE(DATEPARSE("yyyy-MM",[month]))`
- `GM %`: `SUM([gross_margin])/SUM([revenue])`
- `Margin change (pts)`: `([gm_pct_ltm]-[gm_pct_prior12])`
- `Deep discount flag`: `[disc_band]="25%+"`

## Worksheets
1. **Revenue vs margin**: Month (continuous) on Columns; `SUM(revenue)` as bars and `GM %` as a dual-axis line (monthly_kpis).
2. **Margin by channel**: Month on Columns, `AVG(gm_pct)` on Rows, colour = channel; highlight Online marketplace (channel_trend).
3. **Discount bands**: disc_band on Columns; `revenue_share_pct` and `margin_share_pct` as side-by-side bars (discount_bands).
4. **Customer Pareto**: `pct_of_customers` on Columns, `cum_revenue_pct` on Rows, line; add a reference line at 10 (customer_pareto).
5. **Segment x channel heat map**: segment on Rows, channel on Columns, colour = `Margin change (pts)` diverging red-blue (segment_channel).

## Dashboard (1200 x 800)
Title row with the answer sentence from the README; KPI tiles on top (last-12-month GM %, margin lost, top-10% share); sheets 1 and 2 in the middle row, sheets 3 and 4 below, heat map on the right. Filters: month range (applies to sheets 1 and 2), region, category (region_category_month).

Style: navy `#051C2C`, blue `#1F40E6`, red `#D1342F` for the problem series, grey for context; no gridlines; action titles on every sheet.
