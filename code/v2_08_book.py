#!/usr/bin/env python3
"""LANE V2 / Lane 4b — independent test of the B2 book headline from results/b2_daily_<config>.parquet."""
import json, os, sys, glob
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_lib import month_block_boot, ROOT
def ann(r): return float((1+r).prod()**(252/len(r))-1)
def sharpe(r): return float(r.mean()/r.std()*np.sqrt(252))
def maxdd(r):
    c=(1+r).cumprod(); return float((c/c.cummax()-1).min())
out={}; rows=[]
files = sorted(glob.glob(os.path.join(ROOT,"results","b2_daily_*.parquet")))
base = pd.read_parquet(os.path.join(ROOT,"results","b2_daily_xgb_A.parquet")).set_index("date")
spy = base.r_spy; ew = base.r_ew
for f in files:
    n = os.path.basename(f)[len("b2_daily_"):-len(".parquet")]
    d = pd.read_parquet(f).set_index("date")
    r = d.r_book.reindex(base.index).fillna(0.0)
    ex = r - spy
    mo = ex.groupby(ex.index.to_period("M")).sum()          # monthly excess, blocked by month
    lo,hi = month_block_boot(mo*12)
    # Newey-West alpha vs SPY
    X = np.column_stack([np.ones(len(r)), spy.values]); y = r.values
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X@b
    XtX_inv = np.linalg.inv(X.T@X); L = 21
    S = (e[:,None]*X).T @ (e[:,None]*X)
    for l in range(1, L+1):
        w = 1-l/(L+1); u = (e[:,None]*X)
        G = u[l:].T @ u[:-l]; S = S + w*(G+G.T)
    V = XtX_inv @ S @ XtX_inv
    rows.append({"config":n,"ann_pct":round(ann(r)*100,2),"sharpe":round(sharpe(r),3),"maxdd_pct":round(maxdd(r)*100,1),
                 "vs_spy_pp":round((ann(r)-ann(spy))*100,2),"beta":round(float(b[1]),3),
                 "alpha_ann_pct":round(float(b[0]*252*100),2),"alpha_t_nw":round(float(b[0]/np.sqrt(V[0,0])),2),
                 "excess_ann_ci_pp":[round(lo*100,2),round(hi*100,2)]})
out["books"]=sorted(rows, key=lambda r:-r["sharpe"])
print("SPY:", round(ann(spy)*100,2),"%/yr sharpe",round(sharpe(spy),3),"dd",round(maxdd(spy)*100,1),
      "| EW universe:", round(ann(ew)*100,2),"%/yr sharpe",round(sharpe(ew),3),"dd",round(maxdd(ew)*100,1))
print(pd.DataFrame(out["books"]).to_string(index=False))
# paired champion vs each benchmark (monthly blocks of the daily P&L difference)
pairs={}
ch = base.r_book
for n in ("bench_mom121","xgb_AEF_y10","xgbrank_AEF","bench_ear","ridge_core31","xgb_AEF"):
    o = pd.read_parquet(os.path.join(ROOT,"results",f"b2_daily_{n}.parquet")).set_index("date").r_book.reindex(base.index).fillna(0.0)
    diff = ch - o; mo = diff.groupby(diff.index.to_period("M")).sum()
    lo,hi = month_block_boot(mo*12)
    pairs[n]={"champ_ann_pct":round(ann(ch)*100,2),"other_ann_pct":round(ann(o)*100,2),
              "diff_ann_pp":round((ann(ch)-ann(o))*100,2),"paired_ci_pp":[round(lo*100,2),round(hi*100,2)],
              "daily_corr":round(float(np.corrcoef(ch,o)[0,1]),3)}
    print(f"PAIRED BOOK xgb_A - {n}: {pairs[n]['diff_ann_pp']:+.2f}pp/yr CI {pairs[n]['paired_ci_pp']} corr {pairs[n]['daily_corr']}")
out["paired"]=pairs
# vs SPY and vs EW for the champion, plus 5-year split
for tag, sl in (("2016-2020", slice("2016","2020")), ("2021-2026", slice("2021","2026"))):
    r=ch.loc[sl]; s=spy.loc[sl]; e=ew.loc[sl]
    mo=(r-s).groupby((r-s).index.to_period("M")).sum(); lo,hi=month_block_boot(mo*12)
    out[f"champ_{tag}"]={"book_ann_pct":round(ann(r)*100,2),"spy_ann_pct":round(ann(s)*100,2),"ew_ann_pct":round(ann(e)*100,2),
                         "vs_spy_pp":round((ann(r)-ann(s))*100,2),"ci_pp":[round(lo*100,2),round(hi*100,2)],
                         "sharpe":round(sharpe(r),3),"spy_sharpe":round(sharpe(s),3),"maxdd_pct":round(maxdd(r)*100,1)}
    print(tag, out[f"champ_{tag}"])
# deflated Sharpe for the champion across the 30 books actually built
srs = np.array([r["sharpe"] for r in rows]); sr_ch = float(base.r_book.mean()/base.r_book.std()*np.sqrt(252))
from math import erf, sqrt, log
N=len(base); g=float(pd.Series(base.r_book).skew()); k=float(pd.Series(base.r_book).kurt()+3)
M=len(srs); sd=float(srs.std(ddof=1))
emc=0.5772156649
sr0 = sd*((1-emc)*(2*log(M))**0.5 + emc*(2*log(M*np.e**-1))**0.5)/np.sqrt(252)   # expected max SR (daily units)
sr_d = sr_ch/np.sqrt(252)
z = (sr_d - sr0)*np.sqrt(N-1)/np.sqrt(1 - g*sr_d + (k-1)/4*sr_d**2)
dsr = 0.5*(1+erf(z/np.sqrt(2)))
out["dsr_champion_over_30_books"]={"sr_ann":round(sr_ch,3),"sd_sr_across_books":round(sd,3),"M":M,"expected_max_sr_ann":round(sr0*np.sqrt(252),3),"DSR":round(float(dsr),3)}
print("DSR (champion, M=30 books built here):", out["dsr_champion_over_30_books"])
json.dump(out, open(os.path.join(ROOT,"validation","v2_book.json"),"w"), indent=1, default=str)
print("wrote validation/v2_book.json")
