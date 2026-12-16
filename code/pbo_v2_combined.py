#!/usr/bin/env python3
"""U1-v2a (docs/prereg/U1v2a_2026-12-16.md): CSCV PBO and deflated Sharpe over the combined v1 + v2 ledger.
Writes results/pbo_v2_combined.json. Column-pruned reads; float32."""
import itertools, json, os, glob, time
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PRED = os.path.join(ROOT, "validation", "wf_preds"); RES = os.path.join(ROOT, "results")
FLOOR = float(np.log(1e7)); FLOOR100 = float(np.log(1e8)); COST = 0.0025; ACCEPT = "2025-09-01"
log = lambda m: print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
V1 = [json.loads(l)["config"] for l in open(os.path.join(RES, "trial_ledger.jsonl"))][:30]
V2 = ["xgb_A_hl4", "xgb_AEF_hl4", "xgb_A_hl8", "xgb_A_seed11", "xgb_A_seed23", "xgb_A_3seed", "ens_A_AEF", "ens_5", "xgb_A_mom"]
RULES = ["top10_ra_sector", "top10_ra_margin", "top10_rankblend", "top10_ra_floor100", "top5_ra_sector"]

def pick(df, col, k):
    d = df.sort_values(["fdate", col], ascending=[True, False])
    return d.groupby("fdate", group_keys=False).apply(lambda g: g.drop_duplicates("sector").head(k))
def rule_rows(f, rule):                      # copied from code/wf_m022_v2.py
    if rule == "top10_ra_sector": return pick(f, "ra", 10)
    if rule == "top5_ra_sector": return pick(f, "ra", 5)
    if rule == "top10_ra_floor100": return pick(f[f.log_dv20 >= FLOOR100], "ra", 10)
    if rule == "top10_ra_margin": return pick(f[(f.pred > 0) & (f.groupby("fdate").pred.rank(pct=True) >= 0.8)], "ra", 10)
    if rule == "top10_rankblend": return pick(f.assign(blend=f.groupby("fdate").pred.rank(pct=True) - 0.5 * f.groupby("fdate").atr_pct14.rank(pct=True)), "blend", 10)

def cscv(S, nb):
    n = len(S); blocks = np.array_split(np.arange(n), nb); logits = []; X = S.values; k = X.shape[1]
    for comb in itertools.combinations(range(nb), nb // 2):
        isx = np.concatenate([blocks[i] for i in comb]); oos = np.setdiff1d(np.arange(n), isx)
        b = int(np.argmax(X[isx].mean(0))); r = (pd.Series(X[oos].mean(0)).rank().values[b]) / (k + 1); logits.append(np.log(r / (1 - r)))
    return float(np.mean(np.array(logits) < 0)), len(logits)

def dsr(x, M, var_sr, T_eff=None):
    x = np.asarray(x, "float64"); x = x[~np.isnan(x)]; T = len(x); sr = x.mean() / x.std(ddof=1); sk, ku = skew(x), kurtosis(x, fisher=False)
    sr0 = np.sqrt(var_sr) * ((1 - np.euler_gamma) * norm.ppf(1 - 1 / M) + np.euler_gamma * norm.ppf(1 - 1 / (M * np.e)))
    Tn = T_eff or T
    return {"sr": float(sr), "sr0_expected_max": float(sr0), "T": int(T), "T_used": float(Tn), "M": int(M), "dsr": float(norm.cdf((sr - sr0) * np.sqrt(Tn - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)))}

def us():
    ds = pd.read_parquet(os.path.join(ROOT, "data", "dataset_m022.parquet"), columns=["fdate", "symbol", "sector", "daily", "y21", "r_o1_c21", "atr_pct14", "log_dv20", "matured_21"])
    ds = ds[(ds.daily == 0) & (ds.fdate < ACCEPT) & (ds.fdate >= "2016-01-01") & (ds.matured_21 == 1) & ds.y21.notna() & (ds.log_dv20 >= FLOOR)].drop(columns=["daily", "matured_21"])
    for c in ("y21", "r_o1_c21", "atr_pct14", "log_dv20"): ds[c] = ds[c].astype("float32")
    series = {}; missing = []
    for c in V1 + V2:
        p = os.path.join(PRED, f"{c}.parquet")
        if not os.path.exists(p): missing.append(c); continue
        f = ds.merge(pd.read_parquet(p), on=["fdate", "symbol"]); f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
        for r in RULES: series[f"{c}|{r}"] = rule_rows(f, r).groupby("fdate").r_o1_c21.mean() - COST
        log(f"US {c}: {len(f):,} rows")
    S = pd.DataFrame(series); cov = S.notna().mean(); excl = cov[cov < 0.95].index.tolist(); S = S.drop(columns=excl).dropna()
    return S, missing, excl

def glob_ic():
    g = pd.read_parquet(os.path.join(ROOT, "data", "dataset_global.parquet"), columns=["fdate", "symbol", "market", "y21", "daily", "dv20_usd"])
    g = g[(g.daily == 0) & (g.market != "US") & (g.dv20_usd >= 5e6) & g.y21.notna()].drop(columns=["daily", "dv20_usd"]); g["y21"] = g.y21.astype("float32")
    cfgs = ["G_bench_random", "G_bench_atr", "G_bench_rev1m", "G_bench_mom121", "G_bench_resid", "G_ridge_pooled", "G_transfer_US", "G_pooled", "G_pooled_exUS", "G_pooled_hl4", "G_pooled_mkcat"]
    out = {}
    for c in cfgs:
        f = g.merge(pd.read_parquet(os.path.join(ROOT, "validation", "global_preds", f"{c}.parquet"), columns=["fdate", "symbol", "market", "pred"]), on=["fdate", "symbol", "market"])
        grp = f.groupby(["fdate", "market"]); f["rp"] = grp.pred.rank(); f["ry"] = grp.y21.rank()
        cnt = grp.y21.transform("size"); f = f[cnt >= 30]
        ic = f.groupby(["fdate", "market"])[["rp", "ry"]].corr().xs("rp", level=2)["ry"]
        out[c] = ic.groupby(level=0).mean(); log(f"global {c}: {len(f):,} rows, {len(out[c])} dates")
    return pd.DataFrame(out).dropna()

def main():
    res = {"prereg": "docs/prereg/U1v2a_2026-12-16.md", "ts": time.strftime("%Y-%m-%d %H:%M")}
    S, missing, excl = us(); res["us"] = {"cells": int(S.shape[1]), "dates": int(len(S)), "missing_configs": missing, "excluded_low_coverage": excl}
    for nb in (16, 8): res["us"][f"pbo_S{nb}"], res["us"][f"splits_S{nb}"] = cscv(S, nb)
    prod = S[[c for c in S if c.endswith("|top10_ra_sector")]]; res["us"]["pbo_production_rule_only_S16"] = cscv(prod, 16)[0]; res["us"]["production_rule_configs"] = int(prod.shape[1])
    res["us"]["best_cell_in_sample_full"] = S.mean().idxmax(); res["us"]["champion_mean_net_pct"] = float(S["xgb_A|top10_ra_sector"].mean() * 100)
    srs = S.mean() / S.std(ddof=1); var_sr = float(srs.var()); res["us"]["trial_sr_std_per_entry"] = float(np.sqrt(var_sr))
    G = glob_ic(); res["global"] = {"configs": int(G.shape[1]), "dates": int(len(G)), "pbo_S16": cscv(G, 16)[0], "pbo_S8": cscv(G, 8)[0], "best_in_sample_full": G.mean().idxmax(), "ic_mean": {k: round(float(v), 4) for k, v in G.mean().items()}}
    M = int(S.shape[1] + 18); Mg = M + 5201; x = S["xgb_A|top10_ra_sector"].values; T = len(x)
    res["dsr_us_per_entry"] = {"primary_T_eff": dsr(x, M, var_sr, T * 5 / 21), "primary_T": dsr(x, M, var_sr), "with_grid_T_eff": dsr(x, Mg, var_sr, T * 5 / 21)}
    books = {os.path.basename(p)[9:-8]: pd.read_parquet(p).set_index("date").r_book for p in glob.glob(os.path.join(RES, "b2_daily_*.parquet"))}
    bsr = pd.Series({k: v.mean() / v.std() for k, v in books.items()}); bk = books["xgb_A"].values
    res["dsr_us_book_daily"] = {"primary": dsr(bk, M, float(bsr.var())), "with_grid": dsr(bk, Mg, float(bsr.var())), "books": int(len(bsr)), "sr_ann": float(bk.mean() / bk.std() * np.sqrt(252))}
    gsr = G.mean() / G.std(ddof=1)
    res["dsr_global_ic_series"] = dsr(G["G_pooled"].values, M, float(gsr.var()), len(G) * 5 / 21)
    p = res["us"]["pbo_S16"]; d1 = res["dsr_us_per_entry"]["primary_T_eff"]["dsr"]; d2 = res["dsr_us_book_daily"]["primary"]["dsr"]
    res["S4"] = {"pbo_us": p, "dsr_us_entry": d1, "dsr_us_book": d2, "pass": bool(p <= 0.30 and min(d1, d2) >= 0.90), "pbo_global": res["global"]["pbo_S16"], "dsr_global_ic": res["dsr_global_ic_series"]["dsr"]}
    json.dump(res, open(os.path.join(RES, "pbo_v2_combined.json"), "w"), indent=1, default=float); log(json.dumps(res["S4"]))

if __name__ == "__main__": main()
