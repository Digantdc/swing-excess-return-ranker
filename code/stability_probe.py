#!/usr/bin/env python3
"""Day-to-day stability of the M-022 production list: one fit (3 seeds), score the last 12 daily formation dates, measure
consecutive-date overlap of top-30 (score/ATR and raw score) and the sector-capped top-10, per-symbol day-to-day rank
persistence, seed-vs-seed overlap on the same date (refit noise), and the logged 2026-09-08 top-30 vs this fit (refit effect).
Run detached (~11 min): PYTHONWARNINGS=ignore python3 code/stability_probe.py > state/stability_probe.log; writes results/monitoring/stability_probe_<date>.json."""
import json, os, sys, time, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wf_m022 as W
from scipy.stats import spearmanr
ROOT = W.ROOT; t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:5.0f}s] {m}", flush=True)
ch = json.load(open(os.path.join(ROOT, "results", "champion.json"))); d = W.load(); C = W.configs(d); cfg = C[ch["config"]]
feats = cfg["feats"]; lab = cfg.get("label", "y21"); kind = cfg["kind"]
dd = np.sort(d.loc[d.daily == 1, "fdate"].unique()); keep_daily = set(dd[::5])
tr = (d.matured_21 == 1) & d[lab].notna() & (d.fdate >= pd.Timestamp(cfg.get("train_from", "1900-01-01"))) & ((d.daily == 0) | d.fdate.isin(keep_daily))
X = W.rank_transform(d, feats, by=("fdate", "sector") if cfg.get("sector_neutral") else ("fdate",))
itr = np.where(tr)[0]; sdates = dd[-12:]; isc = np.where(d.fdate.isin(sdates))[0]
log(f"train {len(itr):,} rows; scoring {len(isc):,} rows over {len(sdates)} dates {pd.Timestamp(sdates[0]).date()}..{pd.Timestamp(sdates[-1]).date()}")
P = []
for sd in (7, 11, 23):
    P.append(W.fit_predict(kind, X.iloc[itr], np.clip(d[lab].values[itr], -0.5, 0.5), d.fdate.values[itr], X.iloc[isc], dict(cfg, seed=sd))); log(f"seed {sd} done")
f = d.iloc[isc][["symbol", "fdate", "sector", "atr_pct14", "log_dv20", "log_price"]].copy()
for i, sd in enumerate((7, 11, 23)): f[f"p{sd}"] = P[i]
f["score"] = np.mean(P, axis=0); f["elig"] = (f.log_dv20 >= W.FLOOR) & (np.exp(f.log_price) >= 5)
def lists(g, col):
    e = g[g.elig].copy(); e["ra"] = e[col] / e.atr_pct14.clip(lower=0.01)
    top30_ra = e.sort_values("ra", ascending=False).symbol.head(30).tolist(); top30_raw = e.sort_values(col, ascending=False).symbol.head(30).tolist()
    pick10 = e.sort_values("ra", ascending=False).drop_duplicates("sector").head(10).symbol.tolist()
    return top30_ra, top30_raw, pick10
res = {"dates": [str(pd.Timestamp(x).date()) for x in sdates], "consecutive": [], "seed_same_date": [], "util_mean_score": {}}
prev = None; prevg = None
for dt in sdates:
    g = f[f.fdate == dt]; ra, raw, p10 = lists(g, "score")
    res["util_mean_score"][str(pd.Timestamp(dt).date())] = float(g[g.sector == "Utilities"].score.mean())
    # seed-vs-seed on the same date: top-30 (ra) overlap between seed fits
    s_lists = [lists(g, f"p{sd}")[0] for sd in (7, 11, 23)]; s_ov = [len(set(s_lists[i]) & set(s_lists[j])) / 30 for i in range(3) for j in range(i + 1, 3)]
    s_rho = [spearmanr(g[f"p{a}"], g[f"p{b}"]).correlation for a, b in ((7, 11), (7, 23), (11, 23))]
    res["seed_same_date"].append({"date": str(pd.Timestamp(dt).date()), "top30_ra_overlap_mean": float(np.mean(s_ov)), "rank_rho_mean": float(np.mean(s_rho))})
    if prev is not None:
        m = g.merge(prevg[["symbol", "score", "atr_pct14"]], on="symbol", suffixes=("", "_prev"))
        m = m[m.elig]; rho = spearmanr(m.score, m.score_prev).correlation
        rho_ra = spearmanr(m.score / m.atr_pct14.clip(lower=0.01), m.score_prev / m.atr_pct14_prev.clip(lower=0.01)).correlation
        res["consecutive"].append({"date": str(pd.Timestamp(dt).date()), "top30_ra_overlap": len(set(ra) & set(prev[0])) / 30, "top30_raw_overlap": len(set(raw) & set(prev[1])) / 30,
                                   "pick10_overlap": len(set(p10) & set(prev[2])) / 10, "score_rank_rho": float(rho), "score_ra_rank_rho": float(rho_ra), "n": int(len(m))})
    prev = (ra, raw, p10); prevg = g
hist = [json.loads(l) for l in open(os.path.join(ROOT, "results", "monitoring", "history.jsonl"))]
logged = {h["as_of"]: h["top30"] for h in hist}
res["refit_effect"] = {}
for dt in sdates:
    k = str(pd.Timestamp(dt).date())
    if k in logged: res["refit_effect"][k] = {"logged_vs_this_fit_top30_ra_overlap": len(set(logged[k]) & set(lists(f[f.fdate == dt], "score")[0])) / 30}

res["score_quantiles_last"] = f[(f.fdate == sdates[-1]) & f.elig].score.quantile([.1, .5, .9]).round(5).to_dict()
json.dump(res, open(os.path.join(ROOT, "results", "monitoring", f"stability_probe_{time.strftime('%Y-%m-%d')}.json"), "w"), indent=1, default=str)
print(pd.DataFrame(res["consecutive"]).round(3).to_string()); print(pd.DataFrame(res["seed_same_date"]).round(3).to_string()); print("refit", res["refit_effect"]); print("util", {k: round(v, 5) for k, v in res["util_mean_score"].items()})
log("done")
