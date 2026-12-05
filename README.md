# Where is margin leaking? Automating analysis of 3 million sales lines

> **Simulated data:** all figures in this project are generated for demonstration and clearly do not describe a real organization.

## The answer
**Gross margin fell 1.0 points in a year (from 33.1% to 32.1%), about $4.4M of lost margin a year, and the leak is discounting in the online marketplace.** Capping discounts at 25% would recover about $2.6-4.8M a year.

## What we found
1. **Revenue is growing, margin is not.** Net revenue grew from Jan 2024 to Oct 2026 (+14% in the last 12 months) while gross margin slid from 33.4% before June 2025 to 31.7% in October 2026.
2. **Deep discounts earn almost nothing.** Lines discounted 25%+ are 5.8% of revenue but only 1.6% of margin (9% margin vs 38% for lines under 5% discount).
3. **The online marketplace is the leak.** Its margin fell 3.8 points year on year versus 0.1 points for all other channels combined.
4. **Customers are concentrated.** The top 10% of 59,972 customers generate 65% of revenue and 63% of margin.
5. **The pipeline is the product.** 3,006,000 raw lines are cleaned (missing customer: 9,011, bad quantity: 3,032, duplicates removed) and analysed in seconds; `run_monthly.py` rebuilds any month on demand.

## What we recommend
- Cap discount approvals at 25%: +$4.8M margin a year at constant volume, +$2.6M if 30% of deep-discount lines are lost.
- Reprice or restrict marketplace promotions first.
- Use account-level pricing for the top 10% of customers instead of blanket discounts.
- Schedule `run_monthly.py` so leakage shows up within days of month-end.

> **Data note:** All data are simulated. The discount-creep pattern was planted in the generator so the pipeline has something to find; no real company is described. The cap what-if assumes unit costs and non-deep-discount lines are unchanged.

## How we got there
1. Generate (or load) the raw order-line export; clean it in SQL (drop missing customers and bad quantities, remove duplicate lines).

> **[Open the live dashboard](https://devk-stack.github.io/Sales-data-automation-pipeline/dashboard.html)** · [Excel models](excel/) · [Tableau-ready extracts](tableau/) · [Charts](charts/)

![Key chart](charts/01_revenue_vs_margin.png)
2. Run nine DuckDB queries (monthly KPIs, discount bands, channel and segment margin, customer Pareto, what-if on a discount cap).
3. Write charts, an interactive dashboard, a formula-driven Excel workbook, a native-PivotTable workbook, and Tableau-ready extracts.
4. `run_monthly.py --month YYYY-MM` repeats the monthly report automatically.

**Tableau:** `tableau/` holds the extracts and `TABLEAU_BUILD_SPEC.md` (worksheets, calculated fields, layout). The workbook itself is not included; the spec is built so it can be assembled in Tableau in under an hour.

**Data:** Simulated ERP order-line export, 3.0M lines, Jan 2024 - Oct 2026 (generate_data.py, seed 42)

## What is in this folder
| File | Purpose |
|---|---|
| `generate_data.py` | Builds the 3M-line simulated order table (seeded) |
| `queries.sql` | Nine DuckDB SQL queries: cleaning view, KPIs, Pareto, discount bands, what-if |
| `sqlrun.py` | Loads and runs the SQL |
| `analysis.py` | Pipeline: SQL -> pandas -> charts -> Excel -> Tableau extracts |
| `run_monthly.py` | Automation: one command builds any month's report |
| `dashboard.html` | Interactive dashboard |
| `charts/` | Four consulting-style charts |
| `excel/` | Formula dashboard + native PivotTables |
| `tableau/` | Tableau-ready extracts + build spec |
| `reports/` | Example automated monthly report |
| `data/` | Query outputs |

## Reproduce
```bash
pip install pandas numpy duckdb matplotlib plotly xlsxwriter
python generate_data.py     # builds data_raw/order_lines.csv (about 290 MB, not committed)
python analysis.py
python run_monthly.py --month 2026-10
```
