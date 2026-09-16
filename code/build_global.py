#!/usr/bin/env python3
"""M-022 v2 — assemble data/dataset_global.parquet from the per-market datasets (data/mkt/dataset_*.parquet) + the US v1 dataset
(data/dataset_a.parquet, renamed to the A_g schema). Features are stored ALREADY RANKED: cross-sectional features = pct rank within
(market, fdate); date-level regime features = expanding percentile within market over prior formation dates (>= 30 seen), dow/month raw.
Eval columns kept raw. Writes results/global/dataset_global_meta.json. Memory: one market at a time."""
import json, os, glob, time, bisect
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)
A96 = json.load(open(os.path.join(ROOT, "results", "dataset_a_meta.json")))["features"]
DROP = {"days_since_earn", "exp_days_to_earn", "earn_window", "earn_recent", "earn_covered", "ins_net_90", "ins_nbuy_90", "spy_r_5d", "spy_r_21d", "vix", "vix_pct_252", "vix_missing"}
DATE_LEVEL = ["ew_r_5d", "ew_r_21d", "ew_r_63d", "ew_vol_21", "ew_dd_252", "breadth_50", "breadth_200", "disp_21", "share_up_1d", "newhigh_share", "n_names", "idx_r_5d", "idx_r_21d"]
CAL = ["dow", "month"]
A_G = [f for f in A96 if f not in DROP and f not in ("spy_r_5d", "spy_r_21d")] + ["idx_r_5d", "idx_r_21d"]
CS = [f for f in A_G if f not in DATE_LEVEL and f not in CAL]
EVAL = ["y21", "y10", "y42", "y21_c0", "r_o1_c21", "r_o1_c10", "r_o1_c42", "r_c0_c21", "ew_ret_21", "ew_ret_10", "ew_ret_42", "idx_ret_21", "mae_21", "mfe_21", "matured_21", "matured_42", "entry_open", "entry_gap", "daily", "atr_pct14", "beta_63", "log_dv20", "r_12_1", "resid_mom_6_1", "dv20_usd", "close_usd"]
assert len(A_G) == 86, len(A_G)
def expanding_pct(s):
    vals = s.values.astype("float64"); pct = np.full(len(vals), np.nan, "float32"); seen = []
    for i, v in enumerate(vals):
        if len(seen) >= 30 and not np.isnan(v): pct[i] = bisect.bisect_left(seen, v) / len(seen)
        if not np.isnan(v): bisect.insort(seen, v)
    return pct
def transform(d):
    d = d.sort_values(["fdate", "symbol"]).reset_index(drop=True)
    X = d.groupby("fdate")[CS].rank(pct=True).astype("float32")
    out = d[["fdate", "symbol", "sector", "market"]].copy()
    for c in ["dv20_usd", "close_usd"] + [c for c in EVAL if c not in ("dv20_usd", "close_usd")]:
        out[c] = d[c].astype("float32") if c in d.columns else np.float32(np.nan)
    # raw copies of the two eval features are kept under their own names; ranked versions replace the feature columns
    out["atr_pct14"] = d["atr_pct14"].astype("float32"); out["beta_63"] = d["beta_63"].astype("float32"); out["log_dv20"] = d["log_dv20"].astype("float32"); out["r_12_1"] = d["r_12_1"].astype("float32"); out["resid_mom_6_1"] = d["resid_mom_6_1"].astype("float32")
    for c in CS: out["f_" + c] = X[c].values
    dl = d.groupby("fdate")[[c for c in DATE_LEVEL if c in d.columns]].first().sort_index()
    for c in DATE_LEVEL:
        if c in dl.columns: out["f_" + c] = d.fdate.map(pd.Series(expanding_pct(dl[c]), index=dl.index)).astype("float32").values
        else: out["f_" + c] = np.float32(np.nan)
    out["f_dow"] = (d["dow"] / 6.0).astype("float32"); out["f_month"] = (d["month"] / 12.0).astype("float32")
    return out
parts = []; meta = {"markets": {}}
us = pd.read_parquet(os.path.join(ROOT, "data", "dataset_a.parquet"), columns=list(dict.fromkeys(["fdate", "symbol", "sector", "daily"] + [c for c in EVAL if c not in ("idx_ret_21", "dv20_usd", "close_usd", "matured_42")] + ["matured_42", "spy_r_5d", "spy_r_21d", "spy_ret_21"] + [f for f in A_G if f not in ("idx_r_5d", "idx_r_21d")])))
us["market"] = "US"; us["idx_r_5d"] = us.pop("spy_r_5d"); us["idx_r_21d"] = us.pop("spy_r_21d"); us["idx_ret_21"] = us.pop("spy_ret_21"); us["dv20_usd"] = np.exp(us.log_dv20).astype("float32"); us["close_usd"] = np.exp(us.log_price).astype("float32")
log(f"US rows {len(us):,}"); parts.append(transform(us)); meta["markets"]["US"] = {"rows": int(len(us)), "symbols": int(us.symbol.nunique()), "first": str(us.fdate.min().date())}; del us
for f in sorted(glob.glob(os.path.join(ROOT, "data", "mkt", "dataset_*.parquet"))):
    d = pd.read_parquet(f); mk = d.market.iloc[0]
    if mk == "US_dash": log("skip US_dash (validation-only view)"); del d; continue
    if "idx_ret_21" not in d.columns: d["idx_ret_21"] = np.float32(np.nan)
    parts.append(transform(d)); meta["markets"][mk] = {"rows": int(len(d)), "symbols": int(d.symbol.nunique()), "first": str(d.fdate.min().date()), "names_per_date_usd5m_median": float(d[d.dv20_usd >= 5e6].groupby("fdate").size().median())}
    log(f"{mk}: {len(d):,} rows"); del d
g = pd.concat(parts, ignore_index=True); del parts
codes = {m: i for i, m in enumerate(sorted(g.market.unique()))}; g["mkt_code"] = g.market.map(codes).astype("int16"); g["fyear"] = g.fdate.dt.year.astype("int16")
g.to_parquet(os.path.join(ROOT, "data", "dataset_global.parquet"), index=False)
meta.update({"built": time.strftime("%Y-%m-%d %H:%M"), "rows": int(len(g)), "features": ["f_" + c for c in A_G], "n_features": len(A_G), "market_codes": codes, "rows_by_year": {str(k): int(v) for k, v in g.groupby("fyear").size().items()}})
json.dump(meta, open(os.path.join(ROOT, "results", "global", "dataset_global_meta.json"), "w"), indent=1); log(f"global dataset {g.shape}")
