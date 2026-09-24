#!/usr/bin/env python3
"""LANE V2 / Lane 2c — survivorship, informative missingness (coverage flags), cadence and acceptance-window pooling."""
import json, os
import numpy as np, pandas as pd
from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[1])
out = {}
d = pd.read_parquet(os.path.join(ROOT,"data","dataset_m022.parquet"),
    columns=["fdate","symbol","sector","daily","matured_21","n_fwd_bars","y21","r_o1_c21","log_dv20","atr_pct14",
             "earn_covered","fund_covered","days_since_earn","sue","log_mcap_pit","hist_days","log_price"])
px = pd.read_parquet(os.path.join(ROOT,"data","panel.parquet"), columns=["symbol","date","close"])
lastbar = px.groupby("symbol").date.max(); firstbar = px.groupby("symbol").date.min()
d["last_bar"] = d.symbol.map(lastbar); d["dead"] = d.last_bar < pd.Timestamp("2026-06-01")
panel_end = px.date.max(); print("panel ends", panel_end.date())
out["panel_end"] = str(panel_end.date())
out["symbols_in_dataset"] = int(d.symbol.nunique())
out["symbols_dead"] = int(d.loc[d.dead,"symbol"].nunique())
out["row_share_dead"] = round(float(d.dead.mean()),4)
FL = float(np.log(1e7))
w = d[(d.daily==0)&(d.matured_21==1)&(d.log_dv20>=FL)]
by_era = []
for lo,hi,tag in [(2003,2010,"2003-2010"),(2011,2015,"2011-2015"),(2016,2020,"2016-2020"),(2021,2025,"2021-2025")]:
    g = w[(w.fdate.dt.year>=lo)&(w.fdate.dt.year<=hi)]
    by_era.append({"era":tag,"rows":int(len(g)),"share_dead_rows":round(float(g.dead.mean()),4),
                   "names":int(g.symbol.nunique()),"names_dead":int(g.loc[g.dead,"symbol"].nunique()),
                   "mean_r21_alive_pct":round(float(g.loc[~g.dead,"r_o1_c21"].mean()*100),3),
                   "mean_r21_dead_pct":round(float(g.loc[g.dead,"r_o1_c21"].mean()*100),3),
                   "mean_y21_alive_pct":round(float(g.loc[~g.dead,"y21"].mean()*100),3),
                   "mean_y21_dead_pct":round(float(g.loc[g.dead,"y21"].mean()*100),3)})
out["survivorship_by_era"] = by_era
print(pd.DataFrame(by_era).to_string(index=False))
# --- terminal-decline censoring: rows dropped by matured_21 because the name stops trading
d["sess_to_last"] = np.nan
allrows = d[["symbol","fdate","matured_21","n_fwd_bars","last_bar","dead"]]
term = allrows[(allrows.dead) & (allrows.matured_21==0)]
out["rows_dropped_matured21"] = int((d.matured_21==0).sum())
out["rows_dropped_matured21_dead_names"] = int(len(term))
# what did those censored names do over their remaining life?
Cw = px.pivot(index="date", columns="symbol", values="close").astype("float32")
dead_syms = [s for s in d.loc[d.dead,"symbol"].unique() if s in Cw.columns]
rets = {}
for s in dead_syms:
    ser = Cw[s].dropna()
    if len(ser) < 40: continue
    rets[s] = float(ser.iloc[-1]/ser.iloc[-22]-1)     # last 21 sessions of life
r = pd.Series(rets)
out["dead_name_final21_return"] = {"n":int(len(r)),"mean_pct":round(float(r.mean()*100),2),"median_pct":round(float(r.median()*100),2),
                                   "share_neg":round(float((r<0).mean()),3),"p05_pct":round(float(r.quantile(0.05)*100),2)}
print("dead names' final 21 sessions (never labelled):", out["dead_name_final21_return"])
# --- informative missingness: is coverage a proxy for still being listed?
cov = w.groupby(["dead"]).agg(earn_cov=("earn_covered","mean"), fund_cov=("fund_covered","mean"), rows=("y21","size"))
out["coverage_by_survival_pooled"] = cov.round(4).to_dict()
print("\ncoverage by survival (floored weekly rows, all eras):"); print(cov.round(4).to_string())
rows=[]
for lo,hi,tag in [(2003,2010,"2003-2010"),(2011,2015,"2011-2015"),(2016,2020,"2016-2020"),(2021,2025,"2021-2025")]:
    g = w[(w.fdate.dt.year>=lo)&(w.fdate.dt.year<=hi)]
    for dd in (False,True):
        gg = g[g.dead==dd]
        if len(gg)==0: continue
        rows.append({"era":tag,"dead":dd,"rows":len(gg),"earn_covered":round(float(gg.earn_covered.mean()),3),
                     "fund_covered":round(float(gg.fund_covered.mean()),3),
                     "mean_y21_pct":round(float(gg.y21.mean()*100),3)})
out["coverage_by_era_survival"]=rows
print(pd.DataFrame(rows).to_string(index=False))
# --- does the coverage flag itself predict the label? (univariate IC of fund_covered / earn_covered)
def ic(g, col):
    a=g[col].values; b=g.y21.values; m=np.isfinite(a)&np.isfinite(b)
    if m.sum()<=30: return np.nan
    ra=pd.Series(a[m]).rank().values; rb=pd.Series(b[m]).rank().values
    ra=ra-ra.mean(); rb=rb-rb.mean(); den=np.sqrt((ra*ra).sum()*(rb*rb).sum())
    return (ra*rb).sum()/den if den>0 else np.nan
oos = w[(w.fdate>="2016-01-01")&(w.fdate<"2025-09-01")]
for col in ("fund_covered","earn_covered"):
    s = oos.groupby("fdate").apply(lambda g: ic(g,col), include_groups=False).dropna()
    d10 = oos.groupby(col).y21.mean()*100
    out[f"univariate_{col}"] = {"ic_mean":round(float(s.mean()),4),"ic_pos_share":round(float((s>0).mean()),3),
                                "mean_y21_by_flag_pct":{str(k):round(float(v),3) for k,v in d10.items()}}
    print(f"{col}: IC {s.mean():+.4f} pos {float((s>0).mean()):.2f} mean y21 by flag {out[f'univariate_{col}']['mean_y21_by_flag_pct']}")
# --- cadence: weekday rotation, and are acceptance rows ever pooled into weekly OOS?
wk = d[d.daily==0].groupby("fdate").size()
gaps = pd.Series(np.diff(np.sort(d.loc[d.daily==0,"fdate"].unique()))/np.timedelta64(1,"D"))
out["weekly_cohorts"] = {"n_dates":int(len(wk)),"gap_days_median":float(gaps.median()),"gap_days_p95":float(gaps.quantile(0.95)),
                         "dow_mix":{str(k):int(v) for k,v in pd.Series(sorted(d.loc[d.daily==0,'fdate'].unique())).dt.dayofweek.value_counts().items()}}
out["daily_rows"] = {"n_dates":int(d.loc[d.daily==1,"fdate"].nunique()),"first":str(d.loc[d.daily==1,"fdate"].min().date()),
                     "last":str(d.loc[d.daily==1,"fdate"].max().date()),
                     "overlap_with_weekly_dates": int(len(set(d.loc[d.daily==1,'fdate'].unique()) & set(d.loc[d.daily==0,'fdate'].unique())))}
print("\ncadence:", out["weekly_cohorts"]["n_dates"], "weekly dates, median gap", out["weekly_cohorts"]["gap_days_median"],
      "| daily era", out["daily_rows"])
json.dump(out, open(os.path.join(ROOT,"validation","v2_survivorship.json"),"w"), indent=1, default=str)
print("written")
