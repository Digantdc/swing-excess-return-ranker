#!/usr/bin/env python3
"""LANE V2 / Lane 4 — out-of-time and segment performance; paired test vs the best single-feature benchmark."""
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2_lib import *
CH="xgb_A"; out={}
d = load_eval()
p = load_pred(CH); m = d.merge(p, on=["fdate","symbol"], how="inner")
m["y"]=m.y21; m["raw"]=m.r_o1_c21; m["spy"]=m.spy_ret_21
f = m[(m.log_dv20>=FLOOR)&m.y.notna()]
oos = f[(f.fdate<ACCEPT_FROM)&(f.daily==0)].copy(); acc = f[f.fdate>=ACCEPT_FROM].copy()
print(f"OOS rows {len(oos):,} over {oos.fdate.nunique()} dates")
def seg_stats(g, tag):
    ic = per_date_ic(g[["fdate","pred","y"]])
    top = select(g, rule="ra_sector", k=10)
    pdm = top.groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"))
    pdm["vs"]=pdm.raw-pdm.spy
    lo,hi = month_block_boot(pdm.ex)
    return {"seg":tag,"rows":int(len(g)),"dates":int(g.fdate.nunique()),"ic":round(float(ic.mean()),4),
            "excess_pct":round(float(pdm.ex.mean()*100),3),"ci_lo":round(lo*100,3),"ci_hi":round(hi*100,3),
            "vs_spy_pct":round(float(pdm.vs.mean()*100),3),"n_sel_dates":int(len(pdm))}
# --- by year
rows=[seg_stats(g,str(y)) for y,g in oos.groupby(oos.fdate.dt.year)]
rows.append(seg_stats(acc,"accept"))
out["by_year"]=rows; print("\nBY YEAR"); print(pd.DataFrame(rows).to_string(index=False))
# --- by regime: ew_r_63d sign and VIX tercile (date-level)
dl = oos.groupby("fdate").agg(ew=("ew_r_63d","first"), vix=("vix_pct_252","first"))
oos["regime_up"] = oos.fdate.map(dl.ew>0)
vt = pd.qcut(dl.vix.rank(method="first"), 3, labels=["vixLow","vixMid","vixHigh"])
oos["vix_t"] = oos.fdate.map(vt)
rows=[seg_stats(g,f"ew63d_{'up' if k else 'down'}") for k,g in oos.groupby("regime_up")]
rows+=[seg_stats(g,str(k)) for k,g in oos.groupby("vix_t", observed=True)]
out["by_regime"]=rows; print("\nBY REGIME"); print(pd.DataFrame(rows).to_string(index=False))
# --- cross-sectional segments: ATR tercile, size tercile, sector, earnings recency (within-date terciles)
oos["atr_t"] = oos.groupby("fdate").atr_pct14.transform(lambda s: pd.qcut(s.rank(method="first"),3,labels=["atrLow","atrMid","atrHigh"]))
oos["sz_t"]  = oos.groupby("fdate").log_mcap_pit.transform(lambda s: pd.qcut(s.rank(method="first"),3,labels=["szSmall","szMid","szLarge"]) if s.notna().sum()>10 else pd.Series(index=s.index,dtype="object"))
oos["earn_t"] = np.where(oos.days_since_earn.isna(),"noEarnData", np.where(oos.days_since_earn<=10,"earn<=10d", np.where(oos.days_since_earn<=45,"earn 11-45d","earn>45d")))
seg_ic = {}
for col in ("atr_t","sz_t","earn_t","sector"):
    r=[]
    for k,g in oos.groupby(col, observed=True):
        if len(g)<5000: continue
        ic = per_date_ic(g[["fdate","pred","y"]])
        lo,hi = month_block_boot(ic)
        r.append({"seg":str(k),"rows":int(len(g)),"ic":round(float(ic.mean()),4),"ic_lo":round(lo,4),"ic_hi":round(hi,4),
                  "mean_y21_pct":round(float(g.y.mean()*100),3)})
    seg_ic[col]=r; print(f"\nIC BY {col}"); print(pd.DataFrame(r).to_string(index=False))
out["ic_by_segment"]=seg_ic
# --- paired month-block test vs bench_mom121 on the production selection
res_pair={}
for bench in ("bench_mom121","bench_rev1m","bench_resid","bench_random","xgbrank_AEF","xgb_AEF_y10"):
    pb = load_pred(bench); mb = d.merge(pb, on=["fdate","symbol"], how="inner")
    lab = "y10" if bench=="xgb_AEF_y10" else "y21"; rawc = "r_o1_c10" if bench=="xgb_AEF_y10" else "r_o1_c21"; spyc="spy_ret_10" if bench=="xgb_AEF_y10" else "spy_ret_21"
    mb["y"]=mb[lab]; mb["raw"]=mb[rawc]; mb["spy"]=mb[spyc]
    fb = mb[(mb.log_dv20>=FLOOR)&mb.y.notna()]; ob = fb[(fb.fdate<ACCEPT_FROM)&(fb.daily==0)]
    tb = select(ob, rule="ra_sector", k=10).groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"))
    tc = select(oos, rule="ra_sector", k=10).groupby("fdate").agg(ex=("y","mean"), raw=("raw","mean"), spy=("spy","first"))
    mu,lo,hi,n = paired_month_block(tc.ex, tb.ex)
    muv,lov,hiv,_ = paired_month_block(tc.raw-tc.spy, tb.raw-tb.spy)
    res_pair[bench]={"champ_excess_pct":round(float(tc.ex.mean()*100),3),"bench_excess_pct":round(float(tb.ex.mean()*100),3),
                     "diff_pct":round(mu*100,3),"diff_ci_pct":[round(lo*100,3),round(hi*100,3)],"paired_dates":n,
                     "diff_vs_spy_pct":round(muv*100,3),"diff_vs_spy_ci_pct":[round(lov*100,3),round(hiv*100,3)]}
    print(f"PAIRED champion - {bench}: {mu*100:+.3f}pp CI [{lo*100:+.3f},{hi*100:+.3f}] (champ {tc.ex.mean()*100:+.2f}% vs bench {tb.ex.mean()*100:+.2f}%)")
out["paired_vs_benchmarks"]=res_pair
json.dump(out, open(os.path.join(ROOT,"validation","v2_performance.json"),"w"), indent=1, default=str)
print("\nwrote validation/v2_performance.json")
