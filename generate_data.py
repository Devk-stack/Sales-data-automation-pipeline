"""Generate a 3-million-line SIMULATED order table (a stand-in for a company's ERP export).
Seeded, so the same file is produced every time. Nothing here describes a real company."""
import numpy as np, pandas as pd, os, sys
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.join(HERE,"data_raw","order_lines.csv")
N=int(sys.argv[1]) if len(sys.argv)>1 else 3_000_000
rng=np.random.default_rng(42)
months=pd.period_range("2024-01","2026-10",freq="M"); M=len(months)
growth=np.linspace(1.0,1.55,M); season=1+0.18*np.sin((months.month.values-2)/12*2*np.pi)+np.where(months.month.values==11,0.25,0)
w=growth*season; w=w/w.sum()
m_idx=rng.choice(M,N,p=w); day=rng.integers(0,28,N)
date=(months.to_timestamp()[m_idx]+pd.to_timedelta(day,unit="D"))
# customers: 60k, heavy-tailed activity; segment by customer
NC=60_000; act=rng.pareto(1.3,NC)+1; act/=act.sum()
seg_c=rng.choice(["Enterprise","Mid-market","SMB"],NC,p=[.08,.27,.65]); act=act*np.select([seg_c=="Enterprise",seg_c=="Mid-market"],[8,2.5],1); act/=act.sum(); cust=rng.choice(NC,N,p=act)
seg=seg_c[cust]
region_c=rng.choice(["Northeast","Southeast","Midwest","Southwest","West"],NC,p=[.2,.2,.2,.18,.22]); region=region_c[cust]
channel=np.where(seg=="Enterprise",rng.choice(["Direct","Distributor","Online marketplace","Partner"],N,p=[.5,.2,.15,.15]),
         rng.choice(["Direct","Distributor","Online marketplace","Partner"],N,p=[.25,.25,.35,.15]))
# products: 2,000 SKUs in 12 categories
cats=["Sensors","Controllers","Motors","Cables","Enclosures","Software licences","Services","Batteries","Pumps","Valves","Tools","Spares"]
NP=2000; cat_p=rng.integers(0,12,NP); lp=np.round(np.exp(rng.normal(4.2,1.0,NP))*(1+0.25*(cat_p%4)),2)
cr=np.clip(rng.normal(0.62,0.08,NP)-0.18*(cat_p==5)-0.12*(cat_p==6),0.25,0.85)
prod=rng.integers(0,NP,N); list_price=lp[prod]; unit_cost=np.round(list_price*cr[prod],2)
qty=np.clip(rng.geometric(0.35,N),1,40)
# discount: segment + channel base, plus planted discount creep in Online marketplace / Enterprise after Jun 2025
base=np.select([seg=="Enterprise",seg=="Mid-market"],[0.12,0.08],0.04)
base=base+np.where(channel=="Online marketplace",0.04,0)+np.where(channel=="Distributor",0.03,0)
creep=np.where((channel=="Online marketplace")&(m_idx>=17),0.02+0.0035*(m_idx-17),0)
creep+=np.where((seg=="Enterprise")&(channel!="Direct")&(m_idx>=17),0.015,0)
disc=np.clip(rng.gamma(2.0,(base+creep)/2.0),0,0.6); disc=np.round(disc,3)
returned=(rng.random(N)<np.where(channel=="Online marketplace",0.06,0.03)).astype(int)
order_id=(np.arange(N)//2.7).astype(int)+10_000_000
df=pd.DataFrame(dict(order_id=order_id,order_date=date.strftime("%Y-%m-%d"),customer_id=("C"+pd.Series(cust).astype(str).str.zfill(5)).values,
  segment=seg,region=region,channel=channel,sku=("SKU"+pd.Series(prod).astype(str).str.zfill(4)).values,category=np.array(cats)[cat_p[prod]],
  qty=qty,list_price=list_price,discount_pct=disc,unit_cost=unit_cost,returned=returned))
df["line_no"]=df.groupby("order_id").cumcount()+1
# dirty rows (so the pipeline has something to catch)
d=rng.random(N)
df.loc[d<0.003,"customer_id"]=np.nan; df.loc[(d>=0.003)&(d<0.004),"qty"]=-1
dup=df.sample(int(N*0.002),random_state=1); df=pd.concat([df,dup],ignore_index=True)
os.makedirs(os.path.dirname(OUT),exist_ok=True); df.to_csv(OUT,index=False)
print(f"wrote {len(df):,} lines to {OUT} ({os.path.getsize(OUT)/1e6:.0f} MB)")
