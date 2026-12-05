"""Automation: build one month's sales report from the raw order lines.   python run_monthly.py --month 2026-10
Runs the same SQL as the analysis, logs data-quality checks, flags margin and discount alerts, writes reports/<month>_report.xlsx and .md."""
import argparse, os, pandas as pd, sqlrun
HERE=os.path.dirname(os.path.abspath(__file__))
ap=argparse.ArgumentParser(); ap.add_argument("--month",required=True); ap.add_argument("--raw",default=None); a=ap.parse_args()
con,Q=sqlrun.connect(a.raw); m=a.month
dq=con.sql(Q["dq"]).df().iloc[0]
q=lambda sql: con.sql(sql).df()
kpi=q(f"SELECT round(sum(net_rev),0) revenue, round(sum(net_rev-cogs),0) gross_margin, round(100*sum(net_rev-cogs)/sum(net_rev),2) gm_pct, count(DISTINCT order_id) orders, round(100*avg(discount_pct),2) avg_discount_pct FROM clean WHERE returned=0 AND ym='{m}'").iloc[0]
prev=q(f"SELECT round(100*sum(net_rev-cogs)/sum(net_rev),2) gm_pct FROM clean WHERE returned=0 AND ym=strftime(strptime('{m}-01','%Y-%m-%d')-INTERVAL 1 MONTH,'%Y-%m')").iloc[0]
ch=q(f"SELECT channel, round(sum(net_rev),0) revenue, round(100*sum(net_rev-cogs)/sum(net_rev),2) gm_pct, round(100*avg(discount_pct),2) avg_discount_pct FROM clean WHERE returned=0 AND ym='{m}' GROUP BY 1 ORDER BY 2 DESC")
deep=q(f"SELECT customer_id, segment, channel, round(sum(net_rev),0) revenue, round(100*sum(net_rev-cogs)/sum(net_rev),1) gm_pct FROM clean WHERE returned=0 AND ym='{m}' AND discount_pct>0.25 GROUP BY 1,2,3 ORDER BY 4 DESC LIMIT 20")
alerts=[]
if kpi.gm_pct<prev.gm_pct-0.3: alerts.append(f"Gross margin fell {prev.gm_pct-kpi.gm_pct:.2f} pts vs prior month ({prev.gm_pct}% to {kpi.gm_pct}%).")
for _,r in ch.iterrows():
    if r.gm_pct<28: alerts.append(f"{r.channel}: gross margin {r.gm_pct}% is below the 28% floor.")
os.makedirs(os.path.join(HERE,"reports"),exist_ok=True)
base=os.path.join(HERE,"reports",f"{m}_report")
with pd.ExcelWriter(base+".xlsx",engine="xlsxwriter") as w:
    kpi.to_frame("value").to_excel(w,sheet_name="KPIs"); ch.to_excel(w,sheet_name="By channel",index=False); deep.to_excel(w,sheet_name="Deep-discount customers",index=False)
    pd.DataFrame({"check":["raw lines","missing customer","bad quantity","clean lines (after de-duplication)"],"count":[dq.raw_lines,dq.missing_customer,dq.bad_quantity,dq.clean_lines]}).to_excel(w,sheet_name="Data quality",index=False)
md=f"# Sales report {m} (simulated data)\n\n- Net revenue: ${kpi.revenue:,.0f}\n- Gross margin: ${kpi.gross_margin:,.0f} ({kpi.gm_pct}%; prior month {prev.gm_pct}%)\n- Orders: {int(kpi.orders):,}; average discount {kpi.avg_discount_pct}%\n\n## Alerts\n"+("\n".join("- "+x for x in alerts) if alerts else "- None")+f"\n\n## Data quality\nRaw {int(dq.raw_lines):,} lines; {int(dq.missing_customer):,} missing customer, {int(dq.bad_quantity):,} bad quantity; {int(dq.clean_lines):,} clean lines after de-duplication.\n\n## By channel\n{ch.assign(revenue=ch.revenue.astype(int)).to_markdown(index=False)}\n"
open(base+".md","w").write(md); print(md)
