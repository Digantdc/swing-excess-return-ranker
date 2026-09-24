#!/usr/bin/env python3
"""LANE V2 / Lane 3b — independent re-fit of the champion configuration and comparison with results/scores_today.csv."""
import bisect, json, os, sys, time
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[1])
t0=time.time(); log=lambda m: print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)
ch = json.load(open(os.path.join(ROOT,"results","champion.json"))); feats = ch["feats"]
need = sorted(set(feats) | {"fdate","symbol","sector","daily","matured_21","y21","atr_pct14","log_dv20","log_price"})
d = pd.read_parquet(os.path.join(ROOT,"data","dataset_m022.parquet"), columns=need).sort_values(["fdate","symbol"]).reset_index(drop=True)
log(f"loaded {d.shape}")
# --- own rank transform: within-date percentile for cross-sectional features; expanding percentile for date-level ones
nun = d.groupby("fdate")[feats].nunique().max()
coh = [f for f in feats if nun[f] <= 1]; cs = [f for f in feats if f not in coh]
log(f"date-level features: {coh}")
X = pd.DataFrame(index=d.index)
X[cs] = d.groupby("fdate")[cs].rank(pct=True).astype("float32")
for f in coh:
    s = d.groupby("fdate")[f].first().sort_index(); vals = s.values.astype("float64"); pct = np.full(len(vals), np.nan, "float32"); seen=[]
    for i,v in enumerate(vals):
        if len(seen) >= 30 and not np.isnan(v): pct[i] = bisect.bisect_left(seen,v)/len(seen)
        if not np.isnan(v): bisect.insort(seen,v)
    X[f] = d.fdate.map(pd.Series(pct, index=s.index)).astype("float32")
X = X[feats]; log("ranks done")
last = d.fdate.max(); dd = np.sort(d.loc[d.daily==1,"fdate"].unique()); keep_daily=set(dd[::5])
tr = (d.matured_21==1) & d.y21.notna() & ((d.daily==0) | d.fdate.isin(keep_daily))
itr = np.where(tr)[0]; isc = np.where(d.fdate==last)[0]
log(f"train {len(itr):,} rows through {d.fdate.iloc[itr].max().date()}; score {len(isc)} names at {last.date()}")
from xgboost import XGBRegressor
res={}
for seed in (7, 11):
    m = XGBRegressor(n_estimators=500, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.6,
                     min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=6, random_state=seed,
                     objective="reg:pseudohubererror")
    m.fit(X.iloc[itr], np.clip(d.y21.values[itr], -0.5, 0.5)); res[seed] = m.predict(X.iloc[isc]); log(f"fit seed {seed} done")
sc = pd.read_csv(os.path.join(ROOT,"results","scores_today.csv"))
o = d.iloc[isc][["symbol","sector","atr_pct14","log_dv20","log_price"]].copy()
o["mine7"]=res[7]; o["mine11"]=res[11]
mm = o.merge(sc[["symbol","score","score_ra","pick","rank_ra","eligible"]], on="symbol", how="inner")
log(f"matched {len(mm)} of {len(sc)} scored names")
rho_all = spearmanr(mm.mine7, mm.score).correlation
samp = mm.sample(min(300,len(mm)), random_state=7)
rho_300 = spearmanr(samp.mine7, samp.score).correlation
rho_seed = spearmanr(mm.mine7, mm.mine11).correlation
mm["mine_ra"] = mm.mine7/mm.atr_pct14.clip(lower=0.01)
el = mm[(mm.log_dv20>=np.log(1e7)) & (np.exp(mm.log_price)>=5)].sort_values("mine_ra", ascending=False)
mine_picks = el.drop_duplicates("sector").head(10).symbol.tolist()
dev_picks = sc[sc.pick==True].symbol.tolist()
out = {"n_scored": int(len(mm)), "rho_all": float(rho_all), "rho_300_random": float(rho_300), "rho_seed7_vs_seed11": float(rho_seed),
       "pearson_all": float(np.corrcoef(mm.mine7, mm.score)[0,1]),
       "mine_picks": mine_picks, "dev_picks": dev_picks, "overlap": len(set(mine_picks)&set(dev_picks)),
       "seed11_picks": None, "train_rows": int(len(itr)), "last_fdate": str(last.date())}
el11 = mm.assign(ra11=mm.mine11/mm.atr_pct14.clip(lower=0.01))
el11 = el11[(el11.log_dv20>=np.log(1e7)) & (np.exp(el11.log_price)>=5)].sort_values("ra11", ascending=False)
out["seed11_picks"] = el11.drop_duplicates("sector").head(10).symbol.tolist()
out["overlap_seed7_seed11"] = len(set(mine_picks)&set(out["seed11_picks"]))
json.dump(out, open(os.path.join(ROOT,"validation","v2_score_replication.json"),"w"), indent=1)
print(json.dumps(out, indent=1))
