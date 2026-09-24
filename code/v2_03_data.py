#!/usr/bin/env python3
"""LANE V2 / Lane 2 — point-in-time integrity, hand recomputation, survivorship, informative missingness, cadence."""
import json, os, sys
import numpy as np, pandas as pd
from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[1]); GM = os.path.join(os.environ.get("GROWTH_MODEL_DIR", os.path.join(os.path.dirname(ROOT), "growth-model")), "data")
out = {}
DS = os.path.join(ROOT,"data","dataset_m022.parquet")
d = pd.read_parquet(DS, columns=["fdate","symbol","sector","daily","matured_21","y21","r_o1_c21","ew_ret_21","atr_pct14",
                                 "log_dv20","log_price","earn_covered","fund_covered","days_since_earn","sue","ear",
                                 "abn_vol_ear","n_fwd_bars","entry_open","hist_days"])
px = pd.read_parquet(os.path.join(ROOT,"data","panel.parquet"))
px = px.drop_duplicates(["symbol","date"], keep="last").sort_values(["symbol","date"])
# rebuild the same trading-date grid the builder used
C = px.pivot(index="date", columns="symbol", values="close").astype("float32")
O = px.pivot(index="date", columns="symbol", values="open").astype("float32")
for M in (C,O): M[M<=0] = np.nan
cnt = C.notna().sum(axis=1); med = cnt.rolling(21, center=True, min_periods=5).median(); keep = cnt >= 0.5*med
C = C[keep]; O = O[keep]; idx = C.index
print("grid", len(idx), idx.min().date(), idx.max().date())

# ---------- 1. hand-recompute y21 / r_o1_c21 for 3 random matured rows
rng = np.random.RandomState(20260909)
cand = d[(d.matured_21==1) & d.y21.notna() & (d.daily==0)]
picks = cand.iloc[rng.choice(len(cand), 3, replace=False)]
lab = []
for _, r in picks.iterrows():
    i = idx.searchsorted(r.fdate); s = r.symbol
    o1 = O[s].iloc[i+1]; c21 = C[s].iloc[i+1+20]      # 21 sessions of holding: entry O(i+1), exit C(i+21)
    raw = o1 and (c21/o1 - 1)
    same = d[(d.fdate==r.fdate)]
    ew_mean = same[same.matured_21.notna()].r_o1_c21.mean()
    lab.append({"fdate":str(r.fdate.date()),"symbol":s,"stored_r_o1_c21":float(r.r_o1_c21),
                "hand_r_o1_c21":float(raw),"abs_diff":float(abs(raw-r.r_o1_c21)),
                "stored_y21":float(r.y21),"hand_y21_vs_date_mean":float(raw-ew_mean),"date_mean_r":float(ew_mean),
                "entry_open_stored":float(r.entry_open),"entry_open_hand":float(o1),
                "exit_date":str(C.index[i+21].date()),"sessions_held":21})
out["label_recompute"] = lab
for x in lab: print("LABEL", x["symbol"], x["fdate"], "stored", round(x["stored_r_o1_c21"],6), "hand", round(x["hand_r_o1_c21"],6), "diff", round(x["abs_diff"],8))

# ---------- 2. one A feature: r_21d and atr_pct14 recomputed by hand for the same rows
H = px.pivot(index="date", columns="symbol", values="high").astype("float32")[keep]
L = px.pivot(index="date", columns="symbol", values="low").astype("float32")[keep]
dA = pd.read_parquet(DS, columns=["fdate","symbol","r_21d","atr_pct14","px_52wh","log_dv20"])
feat=[]
for _, r in picks.iterrows():
    i = idx.searchsorted(r.fdate); s = r.symbol
    r21 = C[s].iloc[i]/C[s].iloc[i-21] - 1
    prevC = C[s].shift(1); tr = np.maximum(H[s]-L[s], np.maximum((H[s]-prevC).abs(), (L[s]-prevC).abs()))
    atr = tr.ewm(alpha=1/14, adjust=False, min_periods=14).mean().iloc[i]/C[s].iloc[i]
    row = dA[(dA.fdate==r.fdate)&(dA.symbol==s)].iloc[0]
    feat.append({"symbol":s,"fdate":str(r.fdate.date()),"stored_r_21d":float(row.r_21d),"hand_r_21d":float(r21),
                 "stored_atr_pct14":float(row.atr_pct14),"hand_atr_pct14_wilder":float(atr)})
out["feature_A_recompute"] = feat
for x in feat: print("FEAT-A", x["symbol"], "r_21d stored", round(x["stored_r_21d"],6), "hand", round(x["hand_r_21d"],6),
                     "| atr stored", round(x["stored_atr_pct14"],5), "hand", round(x["hand_atr_pct14_wilder"],5))
json.dump(out, open(os.path.join(ROOT,"validation","v2_data_part1.json"),"w"), indent=1)
print("part1 written")
