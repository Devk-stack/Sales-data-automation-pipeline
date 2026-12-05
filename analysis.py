"""P11 - Large-scale sales data automation: 3M order lines -> DuckDB SQL -> pandas -> Excel (formulas + PivotTables) -> Tableau-ready extracts.
All data are SIMULATED (see generate_data.py)."""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
import matplotlib.pyplot as plt, plotly.graph_objects as go
from kit import theme, dash, xl, readme
import sqlrun
HERE=os.path.dirname(os.path.abspath(__file__)); D=lambda *p: os.path.join(HERE,*p)
SRC="Simulated ERP order-line export, 3.0M lines, Jan 2024 - Oct 2026 (generate_data.py, seed 42)"
con,Q=sqlrun.connect()
dq=con.sql(Q["dq"]).df().iloc[0]; mon=con.sql(Q["monthly"]).df(); bands=con.sql(Q["discount_bands"]).df()
bands["o"]=bands.disc_band.map({"0-5%":0,"5-15%":1,"15-25%":2,"25%+":3}); bands=bands.sort_values("o").drop(columns="o").reset_index(drop=True)
par=con.sql(Q["pareto"]).df(); ch=con.sql(Q["channel_trend"]).df(); sc=con.sql(Q["seg_channel"]).df(); rc=con.sql(Q["region_category"]).df(); cap=con.sql(Q["discount_cap"]).df().iloc[0]
for n,d in dict(monthly_kpis=mon,discount_bands=bands,customer_pareto=par,channel_trend=ch,segment_channel=sc,region_category_month=rc).items():
    d.to_csv(D("tableau",n+".csv"),index=False)          # Tableau-ready extracts
for n,d in dict(monthly=mon,discount_bands=bands,seg_channel=sc,discount_cap=cap.to_frame().T).items(): d.to_csv(D("data",n+".csv"),index=False)
# ---------- headline numbers ----------
ltm=mon[mon.month>="2025-11"]; pr=mon[(mon.month>="2024-11")&(mon.month<="2025-10")]
gm_ltm=100*ltm.gross_margin.sum()/ltm.revenue.sum(); gm_pr=100*pr.gross_margin.sum()/pr.revenue.sum()
rev_g=100*(ltm.revenue.sum()/pr.revenue.sum()-1); pre=mon[mon.month<="2025-05"]; gm_pre=100*pre.gross_margin.sum()/pre.revenue.sum(); gm_last=mon.gm_pct.iloc[-1]
lost_pts=gm_pr-gm_ltm; lost_usd=lost_pts/100*ltm.revenue.sum()
n_c=len(par); top10=par[par.customer_rank<=int(0.10*n_c)].gross_margin.sum()/par.gross_margin.sum()*100; top10_rev=par[par.customer_rank<=int(0.10*n_c)].revenue.sum()/par.revenue.sum()*100
b=bands.set_index("disc_band"); deep=b.loc["25%+"]; shallow=b.loc["0-5%"]
cap_gain=cap.cap_same_volume-cap.ltm_margin; cap_gain_low=cap.cap_lose30pct_deep-cap.ltm_margin
mk=sc[sc.channel=="Online marketplace"]; mk_drop=(mk.gm_pct_prior12*mk.rev_prior12).sum()/mk.rev_prior12.sum()-(mk.gm_pct_ltm*mk.rev_ltm).sum()/mk.rev_ltm.sum()
oth=sc[sc.channel!="Online marketplace"]; oth_drop=(oth.gm_pct_prior12*oth.rev_prior12).sum()/oth.rev_prior12.sum()-(oth.gm_pct_ltm*oth.rev_ltm).sum()/oth.rev_ltm.sum()
print(f"GM {gm_pr:.1f}->{gm_ltm:.1f} ({lost_pts:.1f} pts, ${lost_usd/1e6:.1f}M); marketplace drop {mk_drop:.1f} pts vs other {oth_drop:.1f}; top10% cust {top10_rev:.0f}% rev; deep disc {deep.revenue_share_pct}% rev {deep.margin_share_pct}% margin gm {deep.gm_pct}; cap gain {cap_gain/1e6:.1f}M / {cap_gain_low/1e6:.1f}M")
# ---------- charts ----------
fig,ax=plt.subplots(figsize=(8.5,4.8)); x=range(len(mon)); ax.bar(x,mon.revenue/1e6,color=theme.LIGHT,width=.8); ax.set_ylabel("Net revenue ($M)")
ax2=ax.twinx(); ax2.plot(x,mon.gm_pct,color=theme.RED,lw=2.6); ax2.set_ylim(30,37); ax2.set_ylabel("Gross margin %",color=theme.RED); ax2.grid(False); ax2.spines["right"].set_visible(True)
ax.set_xticks(list(x)[::3]); ax.set_xticklabels(mon.month[::3],rotation=45,ha="right",fontsize=8)
theme.titled(fig,f"Revenue grew {rev_g:.0f}% year on year while gross margin slid {lost_pts:.1f} points, costing about ${lost_usd/1e6:.1f}M a year","Net revenue (bars) and gross margin % (line), monthly",SRC); theme.save(fig,D("charts","01_revenue_vs_margin.png"))
fig,ax=plt.subplots(figsize=(8.5,4.6)); xs=np.arange(4); wd=.38
ax.bar(xs-wd/2,bands.revenue_share_pct,wd,color=theme.SKY,label="Share of revenue"); ax.bar(xs+wd/2,bands.margin_share_pct,wd,color=theme.NAVY,label="Share of gross margin")
for i,r in bands.iterrows(): ax.text(i,max(r.revenue_share_pct,r.margin_share_pct)+1.5,f"{r.gm_pct:.0f}% margin",ha="center",fontsize=9,color=theme.RED,fontweight="bold")
ax.set_xticks(xs); ax.set_xticklabels(["0-5%","5-15%","15-25%","25%+"]); ax.set_xlabel("Discount band"); ax.set_ylabel("% of total"); ax.legend(loc="upper right")
theme.titled(fig,f"Lines discounted 25%+ earn {deep.gm_pct:.0f}% margin versus {shallow.gm_pct:.0f}% at under 5% discount","Share of revenue and gross margin by discount band; label = gross margin % in band",SRC); theme.save(fig,D("charts","02_discount_bands.png"))
pc=ch.pivot(index="month",columns="channel",values="gm_pct"); fig,ax=plt.subplots(figsize=(8.5,4.8))
cc={"Online marketplace":theme.RED,"Direct":theme.NAVY,"Distributor":theme.BLUE,"Partner":theme.SKY}
for c in pc.columns: ax.plot(range(len(pc)),pc[c],color=cc[c],lw=3 if c=="Online marketplace" else 1.8,label=c)
ax.set_xticks(range(0,len(pc),3)); ax.set_xticklabels(pc.index[::3],rotation=45,ha="right",fontsize=8); ax.set_ylabel("Gross margin %"); ax.legend(ncol=4,loc="lower left",fontsize=8)
theme.titled(fig,f"The erosion is concentrated in the online marketplace: down {mk_drop:.1f} points versus {oth_drop:.1f} elsewhere","Gross margin % by sales channel, monthly",SRC); theme.save(fig,D("charts","03_channel_margin.png"))
fig,ax=plt.subplots(figsize=(8.5,4.6)); ax.plot(par.pct_of_customers,par.cum_revenue_pct,color=theme.BLUE,lw=2.6); ax.plot([0,100],[0,100],color=theme.GREY,ls="--",lw=1)
ax.axvline(10,color=theme.RED,lw=1); ax.annotate(f"Top 10% of customers\n= {top10_rev:.0f}% of revenue",(10,top10_rev),xytext=(28,top10_rev-22),arrowprops=dict(arrowstyle="-",color=theme.RED),color=theme.RED,fontsize=10,fontweight="bold")
ax.set_xlabel("% of customers (ranked by revenue)"); ax.set_ylabel("Cumulative % of revenue")
theme.titled(fig,f"Revenue is concentrated: the top 10% of {n_c:,} customers generate {top10_rev:.0f}% of revenue","Customer revenue Pareto (Oct 2026 data cut)",SRC); theme.save(fig,D("charts","04_customer_pareto.png"))
# ---------- dashboard ----------
f1=go.Figure([go.Bar(x=mon.month,y=mon.revenue/1e6,name="Net revenue ($M)",marker_color="#D9DEE5"),go.Scatter(x=mon.month,y=mon.gm_pct,name="Gross margin %",yaxis="y2",line=dict(color=theme.RED,width=3))]); f1.update_layout(yaxis2=dict(overlaying="y",side="right",range=[30,37],showgrid=False,title="GM %"),yaxis_title="$M")
f2=go.Figure([go.Bar(x=bands.disc_band,y=bands.revenue_share_pct,name="Share of revenue",marker_color=theme.SKY),go.Bar(x=bands.disc_band,y=bands.margin_share_pct,name="Share of margin",marker_color=theme.NAVY)]); f2.update_layout(barmode="group",yaxis_title="% of total")
f3=go.Figure([go.Scatter(x=pc.index,y=pc[c],name=c,line=dict(color=cc[c],width=4 if c=="Online marketplace" else 2)) for c in pc.columns]); f3.update_layout(yaxis_title="Gross margin %")
f4=go.Figure(go.Scatter(x=par.pct_of_customers,y=par.cum_revenue_pct,line=dict(color=theme.BLUE,width=3))); f4.update_layout(xaxis_title="% of customers",yaxis_title="Cumulative % of revenue")
dash.page(D("dashboard.html"),"Sales Data Automation: Where Is Margin Leaking?",f"A 3M-line order table, cleaned and analysed in SQL in seconds. Gross margin fell {lost_pts:.1f} points year on year; deep discounts in the online marketplace explain most of it. (Simulated data.)",
 [("Order lines processed",f"{dq.raw_lines/1e6:.2f}M",f"{int(dq.raw_lines-dq.clean_lines):,} dropped by data-quality rules"),("Gross margin, last 12 months",f"{gm_ltm:.1f}%",f"was {gm_pr:.1f}% a year earlier"),("Margin lost to discount creep",f"${lost_usd/1e6:.1f}M",f"{lost_pts:.1f} points on LTM revenue"),("Top 10% of customers",f"{top10_rev:.0f}%","of revenue")],
 [("Revenue is growing while margin slides",f1,1),("Deep discounts add revenue but almost no margin",f2,1),("Online marketplace margin is the leak",f3,1),("Customer revenue is concentrated",f4,1)],
 [f"Cap discount approval at 25%: worth ${cap_gain/1e6:.1f}M a year at constant volume, ${cap_gain_low/1e6:.1f}M if 30% of deep-discount lines are lost.","Reprice or restrict marketplace promotions first; that channel carries the largest margin drop.","Protect the top 10% of customers with account-level pricing, not blanket discounts.","Run the monthly pipeline automatically so margin leakage is flagged within days, not quarters."],SRC)
# ---------- Excel ----------
n=len(mon); tabs={"Data":mon,"Discount_bands":bands,"Seg_channel":sc,"Pareto_top":par.head(200)}
kp=[("Net revenue, all months ($)",f"=SUM(Data!B2:B{n+1})","$#,##0,,\"M\""),("Gross margin % (all)",f"=SUM(Data!C2:C{n+1})/SUM(Data!B2:B{n+1})","0.0%"),
    ("Gross margin % (last 12 months)",f"=SUM(Data!C{n-10}:C{n+1})/SUM(Data!B{n-10}:B{n+1})","0.0%"),("Gross margin % (prior 12 months)",f"=SUM(Data!C{n-22}:C{n-11})/SUM(Data!B{n-22}:B{n-11})","0.0%"),
    ("Orders (all months)",f"=SUM(Data!D2:D{n+1})","#,##0")]
cache=[mon.revenue.sum(),mon.gross_margin.sum()/mon.revenue.sum(),ltm.gross_margin.sum()/ltm.revenue.sum(),pr.gross_margin.sum()/pr.revenue.sum(),mon.orders.sum()]
mon_x=mon.copy(); mon_x["gm_pct"]=mon_x.gm_pct
args=(D("excel","P11_Executive_Dashboard.xlsx"),"Sales data automation: margin leakage","Formula-driven KPIs over the monthly SQL output (simulated data).",kp,tabs,
 [dict(table="Data",type="line",cat="month",vals=["gm_pct"],title="Gross margin % by month",anchor="B10",w=620,h=320),dict(table="Discount_bands",type="column",cat="disc_band",vals=["revenue_share_pct","margin_share_pct"],title="Share of revenue vs margin by discount band",anchor="J10",w=520,h=320)],
 ["Cap discount approvals at 25%.","Fix marketplace pricing first.","Automate the monthly margin report."],SRC)
xl._build(*args,cache=cache)
pv=rc.copy(); pv["year"]=pv.month.str[:4]
xl.pivot_workbook(D("excel","P11_Pivot_Analysis.xlsx"),pv[["year","month","region","category","segment","revenue","gross_margin"]],[
 dict(name="Revenue by region and year",rows=["region"],cols=["year"],data=[("revenue","sum")],row=0,col=0),
 dict(name="Gross margin by category and year",rows=["category"],cols=["year"],data=[("gross_margin","sum")],row=10,col=0),
 dict(name="Revenue by segment and region",rows=["segment"],cols=["region"],data=[("revenue","sum")],row=30,col=0)])
# ---------- README ----------
files=[("generate_data.py","Builds the 3M-line simulated order table (seeded)"),("queries.sql","Nine DuckDB SQL queries: cleaning view, KPIs, Pareto, discount bands, what-if"),("sqlrun.py","Loads and runs the SQL"),("analysis.py","Pipeline: SQL -> pandas -> charts -> Excel -> Tableau extracts"),("run_monthly.py","Automation: one command builds any month's report"),("dashboard.html","Interactive dashboard"),("charts/","Four consulting-style charts"),("excel/","Formula dashboard + native PivotTables"),("tableau/","Tableau-ready extracts + build spec"),("reports/","Example automated monthly report"),("data/","Query outputs")]
readme.write(D("README.md"),"Where is margin leaking? Automating analysis of 3 million sales lines",
 f"**Gross margin fell {lost_pts:.1f} points in a year (from {gm_pr:.1f}% to {gm_ltm:.1f}%), about ${lost_usd/1e6:.1f}M of lost margin a year, and the leak is discounting in the online marketplace.** Capping discounts at 25% would recover about ${cap_gain_low/1e6:.1f}-{cap_gain/1e6:.1f}M a year.",
 [f"**Revenue is growing, margin is not.** Net revenue grew from Jan 2024 to Oct 2026 (+{rev_g:.0f}% in the last 12 months) while gross margin slid from {gm_pre:.1f}% before June 2025 to {gm_last:.1f}% in October 2026.",
  f"**Deep discounts earn almost nothing.** Lines discounted 25%+ are {deep.revenue_share_pct:.1f}% of revenue but only {deep.margin_share_pct:.1f}% of margin ({deep.gm_pct:.0f}% margin vs {shallow.gm_pct:.0f}% for lines under 5% discount).",
  f"**The online marketplace is the leak.** Its margin fell {mk_drop:.1f} points year on year versus {oth_drop:.1f} points for all other channels combined.",
  f"**Customers are concentrated.** The top 10% of {n_c:,} customers generate {top10_rev:.0f}% of revenue and {top10:.0f}% of margin.",
  f"**The pipeline is the product.** {int(dq.raw_lines):,} raw lines are cleaned (missing customer: {int(dq.missing_customer):,}, bad quantity: {int(dq.bad_quantity):,}, duplicates removed) and analysed in seconds; `run_monthly.py` rebuilds any month on demand."],
 [f"Cap discount approvals at 25%: +${cap_gain/1e6:.1f}M margin a year at constant volume, +${cap_gain_low/1e6:.1f}M if 30% of deep-discount lines are lost.","Reprice or restrict marketplace promotions first.","Use account-level pricing for the top 10% of customers instead of blanket discounts.","Schedule `run_monthly.py` so leakage shows up within days of month-end."],
 "1. Generate (or load) the raw order-line export; clean it in SQL (drop missing customers and bad quantities, remove duplicate lines).\n2. Run nine DuckDB queries (monthly KPIs, discount bands, channel and segment margin, customer Pareto, what-if on a discount cap).\n3. Write charts, an interactive dashboard, a formula-driven Excel workbook, a native-PivotTable workbook, and Tableau-ready extracts.\n4. `run_monthly.py --month YYYY-MM` repeats the monthly report automatically.\n\n**Tableau:** `tableau/` holds the extracts and `TABLEAU_BUILD_SPEC.md` (worksheets, calculated fields, layout). The workbook itself is not included; the spec is built so it can be assembled in Tableau in under an hour.",
 SRC,files,"pip install pandas numpy duckdb matplotlib plotly xlsxwriter\npython generate_data.py     # builds data_raw/order_lines.csv (about 290 MB, not committed)\npython analysis.py\npython run_monthly.py --month 2026-10",
 caveat="All data are simulated. The discount-creep pattern was planted in the generator so the pipeline has something to find; no real company is described. The cap what-if assumes unit costs and non-deep-discount lines are unchanged.",synthetic=True)
print("DONE")
