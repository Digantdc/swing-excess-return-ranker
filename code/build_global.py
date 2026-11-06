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
def transform(d, dl_prior=None):
    d = d.sort_values(["fdate", "symbol"]).reset_index(drop=True)
    X = d.groupby("fdate")[CS].rank(pct=True).astype("float32")
    out = d[["fdate", "symbol", "sector", "market"]].copy()
    for c in ["dv20_usd", "close_usd"] + [c for c in EVAL if c not in ("dv20_usd", "close_usd")]:
        out[c] = d[c].astype("float32") if c in d.columns else np.float32(np.nan)
    # raw copies of the two eval features are kept under their own names; ranked versions replace the feature columns
    out["atr_pct14"] = d["atr_pct14"].astype("float32"); out["beta_63"] = d["beta_63"].astype("float32"); out["log_dv20"] = d["log_dv20"].astype("float32"); out["r_12_1"] = d["r_12_1"].astype("float32"); out["resid_mom_6_1"] = d["resid_mom_6_1"].astype("float32")
    for c in CS: out["f_" + c] = X[c].values
    dl = d.groupby("fdate")[[c for c in DATE_LEVEL if c in d.columns]].first().sort_index()
    if dl_prior is not None: dl = pd.concat([dl_prior[dl_prior.index < dl.index.min()], dl])   # tail runs: earlier dates from the full build
    for c in DATE_LEVEL:
        if c in dl.columns: out["f_" + c] = d.fdate.map(pd.Series(expanding_pct(dl[c]), index=dl.index)).astype("float32").values
        else: out["f_" + c] = np.float32(np.nan)
    out["f_dow"] = (d["dow"] / 6.0).astype("float32"); out["f_month"] = (d["month"] / 12.0).astype("float32")
    return out
import pyarrow as pa, pyarrow.parquet as pq
if os.environ.get("TAIL"):
    # Daily runs: data/mkt/tail/* (the last sessions per market) -> data/dataset_global_tail.parquet, non-US only (US is scored by score_m022.py).
    # Date-level percentiles rank each tail date against the market's whole history, read (13 columns) from its full per-market file.
    codes = json.load(open(os.path.join(ROOT, "results", "global", "dataset_global_meta.json")))["market_codes"]; parts = []
    for f in sorted(glob.glob(os.path.join(ROOT, "data", "mkt", "tail", "dataset_*.parquet"))):
        d = pd.read_parquet(f); mk = d.market.iloc[0]
        if mk not in codes or mk == "US": log(f"skip {mk}"); continue
        if "idx_ret_21" not in d.columns: d["idx_ret_21"] = np.float32(np.nan)
        full = os.path.join(ROOT, "data", "mkt", os.path.basename(f)); prior = None
        if os.path.exists(full):
            hc = [c for c in DATE_LEVEL if c in pq.ParquetFile(full).schema_arrow.names]
            prior = pd.read_parquet(full, columns=["fdate"] + hc).groupby("fdate")[hc].first().sort_index()
            if prior.index.max() < d.fdate.min(): log(f"WARN {mk}: full history ends {prior.index.max().date()}, before the tail starts {d.fdate.min().date()}")
        else: log(f"WARN {mk}: no full per-market file; regime percentiles use the tail only")
        out = transform(d, prior); out["mkt_code"] = np.full(len(out), codes[mk], dtype="int16"); out["fyear"] = out.fdate.dt.year.astype("int16"); parts.append(out)
        log(f"{mk}: {len(d):,} tail rows {d.fdate.min().date()}..{d.fdate.max().date()}"); del d
    g = pd.concat(parts, ignore_index=True); TAILP = os.path.join(ROOT, "data", "dataset_global_tail.parquet")
    g.to_parquet(TAILP + ".tmp", index=False); os.replace(TAILP + ".tmp", TAILP); log(f"global tail {g.shape}"); raise SystemExit(0)
# Each market is transformed and appended to the output file on its own, so memory holds one market at a time (the old concat of all
# 7.3M rows plus its copy peaked near 10 GB). The file is written to a temp name and swapped in at the end, so readers never see half a file.
OUTP = os.path.join(ROOT, "data", "dataset_global.parquet"); TMP = OUTP + ".tmp"
MKT_FILES = []
for f in sorted(glob.glob(os.path.join(ROOT, "data", "mkt", "dataset_*.parquet"))):
    mk = pq.ParquetFile(f).read_row_group(0, columns=["market"]).column(0)[0].as_py()
    if mk == "US_dash": log("skip US_dash (validation-only view)"); continue
    MKT_FILES.append((f, mk))
codes = {m: i for i, m in enumerate(sorted(["US"] + [mk for _, mk in MKT_FILES]))}
W = {"writer": None, "schema": None, "rows": 0, "ncols": 0, "by_year": {}}
def emit(out, mk):
    out["mkt_code"] = np.full(len(out), codes[mk], dtype="int16"); out["fyear"] = out.fdate.dt.year.astype("int16")
    for y, n in out.groupby("fyear").size().items(): W["by_year"][int(y)] = W["by_year"].get(int(y), 0) + int(n)
    t = pa.Table.from_pandas(out, preserve_index=False)
    if W["writer"] is None: W["schema"] = t.schema; W["writer"] = pq.ParquetWriter(TMP, t.schema)
    else: t = t.cast(W["schema"])
    W["writer"].write_table(t); W["rows"] += len(out); W["ncols"] = out.shape[1]
meta = {"markets": {}}
us = pd.read_parquet(os.path.join(ROOT, "data", "dataset_a.parquet"), columns=list(dict.fromkeys(["fdate", "symbol", "sector", "daily"] + [c for c in EVAL if c not in ("idx_ret_21", "dv20_usd", "close_usd", "matured_42")] + ["matured_42", "spy_r_5d", "spy_r_21d", "spy_ret_21"] + [f for f in A_G if f not in ("idx_r_5d", "idx_r_21d")])))
us["market"] = "US"; us["idx_r_5d"] = us.pop("spy_r_5d"); us["idx_r_21d"] = us.pop("spy_r_21d"); us["idx_ret_21"] = us.pop("spy_ret_21"); us["dv20_usd"] = np.exp(us.log_dv20).astype("float32"); us["close_usd"] = np.exp(us.log_price).astype("float32")
log(f"US rows {len(us):,}"); emit(transform(us), "US"); meta["markets"]["US"] = {"rows": int(len(us)), "symbols": int(us.symbol.nunique()), "first": str(us.fdate.min().date())}; del us
for f, mk in MKT_FILES:
    d = pd.read_parquet(f)
    if "idx_ret_21" not in d.columns: d["idx_ret_21"] = np.float32(np.nan)
    emit(transform(d), mk); meta["markets"][mk] = {"rows": int(len(d)), "symbols": int(d.symbol.nunique()), "first": str(d.fdate.min().date()), "names_per_date_usd5m_median": float(d[d.dv20_usd >= 5e6].groupby("fdate").size().median())}
    log(f"{mk}: {len(d):,} rows"); del d
W["writer"].close(); os.replace(TMP, OUTP)
meta.update({"built": time.strftime("%Y-%m-%d %H:%M"), "rows": W["rows"], "features": ["f_" + c for c in A_G], "n_features": len(A_G), "market_codes": codes, "rows_by_year": {str(k): v for k, v in sorted(W["by_year"].items())}})
json.dump(meta, open(os.path.join(ROOT, "results", "global", "dataset_global_meta.json"), "w"), indent=1); log(f"global dataset ({W['rows']}, {W['ncols']})")
