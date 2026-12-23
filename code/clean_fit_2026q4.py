#!/usr/bin/env python3
"""M-022 US, clean fit (2026-12-23): the served configuration xgb_A86 = xgb_A without the split-adjusted price level and the seven inputs that are
blank for companies that later died (wf_m022.LOOKAHEAD; evidence sp500-dashboard/docs/revalidation/VARIABLES_2026-12.md, addendum 10).
Scores the stored walk-forward predictions (validation/clean_2026q4/xgb_A86_s{7,11,23}.parquet: harness folds, purge and learner, dataset of
2026-12-23) with the harness's own functions, beside the old fit's (validation/retrain_2026q4/xgb_A_s*.parquet) on the same rows.
Writes results/clean_fit_2026q4.json, validation/wf_preds/xgb_A86.parquet (3-seed mean) and the xgb_A86 entry of results/walkforward_m022.json.
  python3 code/clean_fit_2026q4.py"""
import json, os, sys, time, warnings
import numpy as np, pandas as pd
warnings.filterwarnings("ignore"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wf_m022 as W, retrain_q_m022 as Q
ROOT = W.ROOT; log = lambda m: print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True); SEEDS = [7, 11, 23]; ACC = pd.Timestamp(W.ACCEPT_FROM)
pc = lambda x, nb=2000: [round(v, 4) for v in [float(x.mean() * 100)] + [v * 100 for v in W.boot(x, nb)]]
def merged():
    d = Q.load(with_feats=False); d = d[d.y21.notna() & (d.fdate >= "2016-01-01")]
    for s in SEEDS:
        for tag, p in ((f"c{s}", f"validation/clean_2026q4/xgb_A86_s{s}.parquet"), (f"o{s}", f"validation/retrain_2026q4/xgb_A_s{s}.parquet")):
            d = d.merge(pd.read_parquet(os.path.join(ROOT, p)).rename(columns={"pred": tag}), on=["fdate", "symbol"], how="left")
    d["clean"] = d[[f"c{s}" for s in SEEDS]].mean(axis=1, skipna=False); d["old"] = d[[f"o{s}" for s in SEEDS]].mean(axis=1, skipna=False); d["mom"] = d.r_12_1
    return d.rename(columns={"y21": "y", "r_o1_c21": "raw", "spy_ret_21": "spy", "mae_21": "mae"})
def top(f, c): return Q.prod_list(f, c)
def main():
    d = merged(); keep = d.clean.notna(); d[keep][["fdate", "symbol"]].assign(pred=d.clean[keep].astype("float32")).to_parquet(os.path.join(W.PRED_DIR, "xgb_A86.parquet"), index=False)
    ev = d[(d.log_dv20 >= W.FLOOR)]; log(f"{len(ev):,} floored rows"); res = {"ts": time.strftime("%Y-%m-%d %H:%M"), "prereg": "sp500-dashboard/docs/prereg/VAR1/ADDENDUM-10.md", "dataset_built": json.load(open(os.path.join(ROOT, "results", "dataset_meta.json"))).get("built"), "dropped_inputs": list(W.LOOKAHEAD), "ci": "95%, month-block bootstrap, 2,000 draws"}
    wf = ev[(ev.daily == 0) & (ev.fdate < ACC) & ev.clean.notna()]; acc = ev[(ev.fdate >= ACC) & ev.clean.notna()]
    H = {}; folds = {}
    for nm, f in [(str(y), wf[wf.fdate.dt.year == y]) for y in range(2016, 2026)] + [("accept", acc)]:
        m = W.evaluate(f.reset_index(drop=True), f.clean.values.astype("float64"), 21); m["n_test"] = int(len(f)); folds[nm] = m
    pooled = W.evaluate(wf.reset_index(drop=True), wf.clean.values.astype("float64"), 21); s = pooled["screen"]; r = pooled["sel"]["top10_ra_sector"]; a = folds["accept"]["sel"]["top10_ra_sector"]; yrs = [str(y) for y in range(2016, 2026)]
    gates = {"S1_ic": bool(s["ic_mean"] >= 0.03 and s["ic_ci"][0] > 0 and sum(folds[y]["screen"]["ic_mean"] > 0 for y in yrs) >= 7), "S1_ic_years_pos": int(sum(folds[y]["screen"]["ic_mean"] > 0 for y in yrs)),
             "S2_excess": bool(r["excess_mean_pct"] >= 0.8 and r["excess_ci_pct"][0] > 0), "S3_book": bool(r["vs_spy_ci_pct"][0] > 0 and r["years_vs_spy_pos"] >= 6), "S5_accept_same_sign": bool(a.get("excess_mean_pct", -1) > 0 and a.get("vs_spy_pct", -1) > 0)}
    p = os.path.join(ROOT, "results", "walkforward_m022.json"); J = json.load(open(p))
    J["xgb_A86"] = {"config": {"kind": "xgb_reg", "seeds": SEEDS, "note": "3-seed mean of stored fits (validation/clean_2026q4); xgb_A without wf_m022.LOOKAHEAD"}, "n_feats": 86, "label": "y21", "folds": folds, "pooled": pooled, "gates": gates, "ts": res["ts"]}
    json.dump(J, open(p, "w"), indent=1, default=str); res["pooled"] = pooled; res["gates"] = gates; res["accept"] = folds["accept"]; log(f"harness entry written; gates {gates}")
    both = wf[wf.old.notna()]; L = {c: top(both, c).groupby("fdate").y.mean() for c in ("clean", "old", "mom")}; vs = {c: top(both, c).assign(v=lambda x: x.raw - x.spy).groupby("fdate").v.mean() for c in ("clean", "old", "mom")}
    res["same_rows_2016_25"] = {"rows": int(len(both)), "dates": int(both.fdate.nunique()), **{c: {"excess": pc(L[c]), "h1_2016_20": pc(L[c][L[c].index.year <= 2020]), "h2_2021_25": pc(L[c][L[c].index.year >= 2021]), "vs_spy": pc(vs[c])} for c in L}, "clean_minus_old": pc(L["clean"] - L["old"]), "clean_minus_mom121": pc((L["clean"] - L["mom"]).dropna()), "old_minus_mom121": pc((L["old"] - L["mom"]).dropna())}
    b2 = acc[acc.old.notna()]; La = {c: top(acc if c != "old" else b2, c).groupby("fdate").y.mean() for c in ("clean", "old", "mom")}; va = top(acc, "clean").assign(v=lambda x: x.raw - x.spy).groupby("fdate").v.mean()
    res["since_2025_09"] = {"dates": int(acc.fdate.nunique()), "first": str(acc.fdate.min().date()), "last": str(acc.fdate.max().date()), **{c: {"excess": pc(La[c])} for c in La}, "clean_vs_spy": pc(va), "clean_minus_old": pc((La["clean"] - La["old"]).dropna()), "clean_minus_mom121": pc((La["clean"] - La["mom"]).dropna())}
    wk = wf[wf.fdate.isin(np.sort(wf.fdate.unique())[::4])]; rr = []; ov = []
    from scipy.stats import spearmanr
    T = {s_: top(wk, f"c{s_}") for s_ in SEEDS}; T = {k: v.groupby("fdate").symbol.agg(set) for k, v in T.items()}
    for i, j in ((7, 11), (7, 23), (11, 23)):
        rr += [spearmanr(g[f"c{i}"], g[f"c{j}"]).correlation for _, g in wk.groupby("fdate")]; ov += [len(T[i][k] & T[j][k]) for k in T[i].index]
    res["seed_spread"] = {"rank_agreement": round(float(np.mean(rr)), 3), "picks_changed_of_10": round(10 - float(np.mean(ov)), 1)}
    json.dump(res, open(os.path.join(ROOT, "results", "clean_fit_2026q4.json"), "w"), indent=1, default=float)
    log("IC %.4f %s | list %s | halves %s %s | vs SPY %s" % (s["ic_mean"], np.round(s["ic_ci"], 4), res["same_rows_2016_25"]["clean"]["excess"], res["same_rows_2016_25"]["clean"]["h1_2016_20"], res["same_rows_2016_25"]["clean"]["h2_2021_25"], res["same_rows_2016_25"]["clean"]["vs_spy"]))
    print(json.dumps({k: res[k] for k in ("same_rows_2016_25", "since_2025_09", "seed_spread", "gates")}, indent=0))
if __name__ == "__main__": main()
