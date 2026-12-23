#!/usr/bin/env python3
"""Lane C2 — calibration of predicted excess (decile realised excess per year; rank-bin lift bands for the card), CSCV probability
of backtest overfitting and deflated Sharpe across every configuration's per-date production-selection series.
Reads validation/wf_preds/*.parquet + dataset; writes results/calibration_m022.json, results/lift_bands_<config>.json,
results/pbo_m022.json, results/CALIBRATION_M022.md."""
import json, os, itertools, sys, time
import numpy as np, pandas as pd
from scipy.stats import norm, skew, kurtosis
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PRED = os.path.join(ROOT, "validation", "wf_preds"); RES = os.path.join(ROOT, "results")
FLOOR = float(np.log(1e7)); BINS = [0.005, 0.01, 0.02, 0.05, 0.10, 0.20, 1.0]; SEED = 7
ds = pd.read_parquet(os.path.join(ROOT, "data", "dataset_m022.parquet"), columns=["fdate", "symbol", "y21", "r_o1_c21", "spy_ret_21", "atr_pct14", "sector", "log_dv20", "daily", "matured_21"])
ds = ds[(ds.matured_21 == 1) & ds.y21.notna()]; ds["fyear"] = ds.fdate.dt.year
wf = json.load(open(os.path.join(RES, "walkforward_m022.json"))); cfgs = [c for c in wf if os.path.exists(os.path.join(PRED, f"{c}.parquet"))]
ONLY = [c for c in sys.argv[1:] if c in cfgs]; cfgs = ONLY or cfgs          # named configurations: refresh their bands and calibration only, no PBO
calib = {}; series = {}
for c in cfgs:
    d = ds.merge(pd.read_parquet(os.path.join(PRED, f"{c}.parquet")), on=["fdate", "symbol"]); fl = d[d.log_dv20 >= FLOOR].copy()
    fl["ra"] = fl.pred / fl.atr_pct14.clip(lower=0.01)
    top = fl[fl.daily == 0].sort_values(["fdate", "ra"], ascending=[True, False]).groupby("fdate", group_keys=False).apply(lambda g: g.drop_duplicates("sector").head(10))
    series[c] = top.groupby("fdate").r_o1_c21.mean() - 0.0025
    # decile realised excess per year (rank of the raw score)
    yrs = {}
    for y, g in fl[fl.daily == 0].groupby("fyear"):
        g = g.assign(dec=pd.qcut(g.pred.rank(method="first"), 10, labels=False)); t = g.groupby("dec").agg(pred=("pred", "mean"), y=("y21", "mean"), pos=("y21", lambda s: float((s > 0).mean())), n=("y21", "size"))
        yrs[str(y)] = {"decile_excess_pct": [round(v * 100, 3) for v in t.y], "decile_share_pos": [round(v, 3) for v in t.pos], "monotone": bool(t.y.is_monotonic_increasing), "d10_d1_pct": float((t.y.iloc[-1] - t.y.iloc[0]) * 100), "slope": float(np.polyfit(np.arange(10), t.y.values, 1)[0] * 100)}
    fl["rp"] = fl.groupby("fdate").pred.rank(ascending=False, method="first") / fl.groupby("fdate").pred.transform("size")
    fl["bin"] = pd.cut(fl.rp, [0] + BINS, labels=[f"top{b*100:g}%" if b < 1 else "rest" for b in BINS])
    per = fl[fl.daily == 0].groupby(["fyear", "bin"], observed=True).agg(ex=("y21", "mean"), pos=("y21", lambda s: float((s > 0).mean())), n=("y21", "size")).reset_index()
    acc = fl[fl.daily == 1].groupby("bin", observed=True).agg(ex=("y21", "mean"), pos=("y21", lambda s: float((s > 0).mean())))
    bands = []
    for lbl, upto in zip(per.bin.cat.categories, BINS):
        g = per[per.bin == lbl]; bands.append({"label": lbl, "upto": upto, "excess_median_pct": float(g.ex.median() * 100), "excess_min_pct": float(g.ex.min() * 100), "share_pos_median": float(g.pos.median()), "years_pos": int((g.ex > 0).sum()), "years": int(len(g)),
                                                "accept_excess_pct": float(acc.loc[lbl, "ex"] * 100) if lbl in acc.index else None, "accept_share_pos": float(acc.loc[lbl, "pos"]) if lbl in acc.index else None})
    json.dump({"config": c, "bands": bands}, open(os.path.join(RES, f"lift_bands_{c}.json"), "w"), indent=1)
    mono = sum(v["monotone"] for v in yrs.values()); calib[c] = {"years": yrs, "summary": {"years_monotone": mono, "n_years": len(yrs), "median_d10_d1_pct": float(np.median([v["d10_d1_pct"] for v in yrs.values()])), "min_d10_d1_pct": float(min(v["d10_d1_pct"] for v in yrs.values())), "rank_valid": bool(mono >= len(yrs) * 0.6 and min(v["d10_d1_pct"] for v in yrs.values()) > -0.5)}, "bands": bands}
    print(f"{c}: monotone {mono}/{len(yrs)} d10-d1 med {calib[c]['summary']['median_d10_d1_pct']:+.2f}% min {calib[c]['summary']['min_d10_d1_pct']:+.2f}% | top1% excess med {bands[1]['excess_median_pct']:+.2f}% min {bands[1]['excess_min_pct']:+.2f}%", flush=True)
if ONLY: calib = {**json.load(open(os.path.join(RES, "calibration_m022.json"))), **calib}
json.dump(calib, open(os.path.join(RES, "calibration_m022.json"), "w"), indent=1, default=str)
if ONLY: sys.exit(0)
S = pd.DataFrame(series).dropna(how="all"); S = S.loc[:, S.notna().mean() > 0.95].dropna(); names = list(S.columns); n = len(S); nb = 8; blocks = np.array_split(np.arange(n), nb); logits = []
for comb in itertools.combinations(range(nb), nb // 2):
    isx = np.concatenate([blocks[i] for i in comb]); oos = np.concatenate([blocks[i] for i in range(nb) if i not in comb]); best = S.iloc[isx].mean().idxmax(); r = (S.iloc[oos].mean().rank() / (len(names) + 1))[best]; logits.append(float(np.log(r / (1 - r))))
pbo = float(np.mean(np.array(logits) < 0)); ledger_n = sum(1 for _ in open(os.path.join(RES, "trial_ledger.jsonl"))) if os.path.exists(os.path.join(RES, "trial_ledger.jsonl")) else len(names)
def dsr(x, M):
    x = np.asarray(x, "float64"); T = len(x); sr = x.mean() / x.std(ddof=1); sk, ku = skew(x), kurtosis(x, fisher=False)
    v = np.var([S[c].mean() / S[c].std(ddof=1) for c in names]) if len(names) > 1 else 1.0 / T
    sr0 = np.sqrt(v) * ((1 - np.euler_gamma) * norm.ppf(1 - 1 / M) + np.euler_gamma * norm.ppf(1 - 1 / (M * np.e)))
    return {"sr_per_entry": float(sr), "sr_ann_x12": float(sr * np.sqrt(12)), "sr0_expected_max": float(sr0), "T": int(T), "trials": int(M), "dsr_prob": float(norm.cdf((sr - sr0) * np.sqrt(T - 1) / np.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2))), "skew": float(sk), "kurt": float(ku)}
best = S.mean().idxmax(); out = {"configs": names, "n_entries": int(n), "pbo": pbo, "best_by_mean": best, "mean_net_per_entry_pct": (S.mean() * 100).round(3).to_dict(), "dsr": {c: dsr(S[c].values, max(ledger_n, len(names))) for c in names}}
json.dump(out, open(os.path.join(RES, "pbo_m022.json"), "w"), indent=1)
with open(os.path.join(RES, "CALIBRATION_M022.md"), "w") as f:
    f.write(f"# M-022 calibration, lift bands, PBO — {time.strftime('%Y-%m-%d %H:%M')}\n\n**CSCV PBO** across {len(names)} configurations on the per-entry net return of the production selection: **{pbo:.2f}**; best-by-mean `{best}` deflated-Sharpe probability {out['dsr'][best]['dsr_prob']:.2f} (trials {max(ledger_n, len(names))}).\n\n| config | net/entry % | tranche SR ×12 | DSR p | decile-monotone yrs | d10−d1 med/min % | top1% excess med/min % | top5% excess med/min % | rank-valid |\n|---|---|---|---|---|---|---|---|---|\n")
    for c in names:
        s = calib[c]["summary"]; b = {x["label"]: x for x in calib[c]["bands"]}; dd = out["dsr"][c]
        f.write(f"| {c} | {out['mean_net_per_entry_pct'][c]:+.2f} | {dd['sr_ann_x12']:.2f} | {dd['dsr_prob']:.2f} | {s['years_monotone']}/{s['n_years']} | {s['median_d10_d1_pct']:+.2f}/{s['min_d10_d1_pct']:+.2f} | {b['top1%']['excess_median_pct']:+.2f}/{b['top1%']['excess_min_pct']:+.2f} | {b['top5%']['excess_median_pct']:+.2f}/{b['top5%']['excess_min_pct']:+.2f} | {s['rank_valid']} |\n")
open(os.path.join(ROOT, "state", "CALIB_DONE"), "w").write(time.strftime("%Y-%m-%d %H:%M")); print("done")
