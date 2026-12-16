#!/usr/bin/env python3
"""M-022 quarterly retrain re-check (docs/prereg/RETRAIN_2026-12-16.md): refit the champion xgb_A on the rebuilt dataset
on the identical v1 walk-forward folds, one seed per invocation (so each run is a short checkpointed chunk).
  python3 code/retrain_q_m022.py fit <seed>     -> validation/retrain_2026q4/xgb_A_s<seed>.parquet (fdate, symbol, pred)
  python3 code/retrain_q_m022.py eval           -> results/retrain_2026q4.json
Reads only the needed columns, float32. Never touches the live scorer's files."""
import json, os, sys, time
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import wf_m022 as W
from scipy.stats import spearmanr
ROOT = W.ROOT; OUTD = os.path.join(ROOT, "validation", "retrain_2026q4"); os.makedirs(OUTD, exist_ok=True)
RES = os.path.join(ROOT, "results", "retrain_2026q4.json")
log = lambda m: print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
CH = json.load(open(os.path.join(ROOT, "results", "champion.json"))); FEATS = CH["feats"]
EARN = ["earn_covered", "days_since_earn", "exp_days_to_earn", "earn_window", "earn_recent"]     # C6c: inputs derived from the 8-K symbol map
TAG = ""
if os.environ.get("DROP_EARN"): FEATS = [f for f in FEATS if f not in EARN]; TAG = "_noearn"      # docs/prereg/C6_2026-12-16.md
if os.environ.get("CIK_FIX"): TAG = "_cikfix"                                                      # docs/prereg/C6e_2026-12-16.md

def fix_earn(d):
    """C6e: the five earnings inputs recomputed (builder formulas) for the names that died and have a CIK in results/cik_map_dying.json."""
    from earn_dying import earn_dates_dying
    ed = earn_dates_dying(ROOT); n = 0
    for s, idx in d.groupby("symbol").indices.items():
        e = ed.get(s)
        if e is None or len(e) == 0: continue
        fd = d.fdate.values[idx].astype("datetime64[ns]"); k = np.searchsorted(e, fd, side="right") - 1; ok = k >= 0
        v = np.full(len(idx), np.nan, "float32"); v[ok] = (fd[ok] - e[k[ok]]).astype("timedelta64[D]").astype("float32"); v[v > 400] = np.nan
        na = np.isnan(v); ix = d.index[idx]
        d.loc[ix, "days_since_earn"] = v; d.loc[ix, "exp_days_to_earn"] = np.where(v <= 120, 91 - v, np.nan).astype("float32")
        d.loc[ix, "earn_window"] = np.where(na, np.nan, (v >= 77) & (v <= 100)).astype("float32"); d.loc[ix, "earn_recent"] = np.where(na, np.nan, v <= 5).astype("float32")
        d.loc[ix, "earn_covered"] = (~na).astype("float32"); n += 1
    log(f"earnings inputs rebuilt for {n} names that died"); return d
EVC = ["fdate", "symbol", "sector", "daily", "y21", "r_o1_c21", "spy_ret_21", "atr_pct14", "beta_63", "log_dv20", "mae_21", "matured_21", "r_12_1"]

def load(with_feats=True):
    import pyarrow.parquet as pq
    cols = list(dict.fromkeys(EVC + (FEATS if with_feats else [])))
    t = pq.read_table(W.DS_PATH, columns=cols); d = pd.DataFrame(index=range(t.num_rows))
    for c in cols:                              # column by column, downcast at once (avoids a whole float64 frame)
        v = t.column(c).to_pandas(); d[c] = v.astype("float32") if v.dtype == "float64" else v; t = t.drop([c])
    del t
    d = d.sort_values(["fdate", "symbol"]).reset_index(drop=True); d["fyear"] = d.fdate.dt.year
    return d

def folds(d):
    out = []
    for Y in W.OOS_YEARS:
        out.append((str(Y), (d.fyear == Y) & (d.daily == 0) & (d.fdate < W.ACCEPT_FROM), pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=W.PURGE_DAYS)))
    out.append(("accept", d.fdate >= W.ACCEPT_FROM, pd.Timestamp(W.ACCEPT_FROM) - pd.Timedelta(days=W.PURGE_DAYS)))
    return out

def fit(seed):
    p_out = os.path.join(OUTD, f"xgb_A{TAG}_s{seed}.parquet")
    if os.path.exists(p_out): log(f"seed {seed} done already"); return
    d = load(); log(f"loaded {d.shape}")
    if TAG == "_cikfix": d = fix_earn(d)
    X = pd.DataFrame(index=d.index)            # memory: rank one column at a time (identical to W.rank_transform, which ranks columns independently)
    for f in FEATS: X[f] = W.rank_transform(d[["fdate", f]], [f])[f].values; d.drop(columns=f, inplace=True)
    import gc; gc.collect(); log("ranked")
    mat = (d.matured_21 == 1) & d.y21.notna(); train_from = pd.Timestamp(CH.get("train_from", "1900-01-01")); preds = np.full(len(d), np.nan, "float32")
    for tag, test, cutoff in folds(d):
        itr = np.where(mat & (d.fdate <= cutoff) & (d.fdate >= train_from) & (d.daily == 0))[0]; ite = np.where(test & d.y21.notna())[0]
        if len(ite) == 0: continue
        t1 = time.time(); preds[ite] = W.fit_predict("xgb_reg", X.iloc[itr], np.clip(d.y21.values[itr], -0.5, 0.5), d.fdate.values[itr], X.iloc[ite], dict(CH, seed=seed))
        log(f"seed {seed} fold {tag}: train {len(itr):,} test {len(ite):,} ({time.time()-t1:.0f}s)")
    k = ~np.isnan(preds)
    pd.DataFrame({"fdate": d.fdate[k].values, "symbol": d.symbol[k].values, "pred": preds[k]}).to_parquet(p_out, index=False)
    with open(os.path.join(ROOT, "results", "trial_ledger.jsonl"), "a") as f:
        f.write(json.dumps({"config": f"xgb_A{TAG}_retrain2026q4_s{seed}", "cfg": {"kind": "xgb_reg", "seed": seed, "prereg": "docs/prereg/RETRAIN_2026-12-16.md"}, "n_feats": len(FEATS), "label": "y21", "ts": time.strftime("%Y-%m-%d %H:%M")}) + "\n")
    log(f"seed {seed} saved {k.sum():,} preds")

def boot_diff(per, nb=2000):
    return W.boot(per, nb)

def prod_list(f, col):
    f = f.assign(ra=f[col] / f.atr_pct14.clip(lower=0.01)).sort_values(["fdate", "ra"], ascending=[True, False])
    return f.groupby("fdate", group_keys=False).apply(lambda g: g.drop_duplicates("sector").head(10))

def evaluate():
    d = load(with_feats=False)
    ev = d[d.y21.notna() & (d.log_dv20 >= W.FLOOR)].copy()
    seeds = [7, 11, 23]
    for s in seeds:
        p = pd.read_parquet(os.path.join(OUTD, f"xgb_A_s{s}.parquet")).rename(columns={"pred": f"p{s}"}); ev = ev.merge(p, on=["fdate", "symbol"], how="left")
    old = pd.read_parquet(os.path.join(ROOT, "validation", "wf_preds", "xgb_A.parquet")).rename(columns={"pred": "p_old"}); ev = ev.merge(old, on=["fdate", "symbol"], how="left")
    ev["p_ens"] = ev[[f"p{s}" for s in seeds]].mean(axis=1); ev["p_mom"] = ev.r_12_1
    ev["y"] = ev.y21; ev["raw"] = ev.r_o1_c21; ev["spy"] = ev.spy_ret_21; ev["mae"] = ev.mae_21
    ev = ev[ev.p7.notna()]
    wf = ev[(ev.fdate < W.ACCEPT_FROM) & (ev.daily == 0)]; acc = ev[ev.fdate >= W.ACCEPT_FROM]
    res = {"prereg": "docs/prereg/RETRAIN_2026-12-16.md", "dataset_built": json.load(open(os.path.join(ROOT, "results", "dataset_meta.json"))).get("built"), "ts": time.strftime("%Y-%m-%d %H:%M"),
           "rows_wf": int(len(wf)), "rows_accept": int(len(acc)), "accept_dates": [str(acc.fdate.min().date()), str(acc.fdate.max().date())], "accept_n_dates": int(acc.fdate.nunique())}
    def summ(f, col):
        s = W.screening(f.assign(pred=f[col])); sel = W.selections(f.assign(pred=f[col]), 21)["top10_ra_sector"]
        return {"ic": s["ic_mean"], "ic_ci": s["ic_ci"], "ic_pos_share": s["ic_pos_share"], "dates": s["dates"], "ra10_excess_pct": sel["excess_mean_pct"], "ra10_excess_ci_pct": sel["excess_ci_pct"], "ra10_vs_spy_pct": sel["vs_spy_pct"]}
    for era, f in (("wf_2016_25", wf), ("accept_forward", acc)):
        res[era] = {c: summ(f, c) for c in ["p7", "p11", "p23", "p_ens", "p_mom"]}
        yr = {}
        for c in ["p7", "p_ens", "p_mom"]:
            ic = f.groupby("fdate")[[c, "y"]].apply(lambda g: spearmanr(g[c], g.y).correlation if len(g) > 30 else np.nan).dropna()
            yr[c] = {str(k): round(float(v), 4) for k, v in ic.groupby(ic.index.year).mean().items()}
        res[era]["ic_by_year"] = yr
        # paired vs 12-1 momentum, production lists
        for c in ["p7", "p_ens"]:
            a = prod_list(f, c).groupby("fdate").y.mean(); b = prod_list(f, "p_mom").groupby("fdate").y.mean(); both = a.index.intersection(b.index); diff = (a[both] - b[both])
            res[era][f"paired_{c}_minus_mom121_pct"] = {"mean": float(diff.mean() * 100), "ci": [x * 100 for x in boot_diff(diff)], "dates": int(len(diff))}
    # before / after on shared rows (v1 saved preds vs new seed 7)
    sh = wf[wf.p_old.notna()]
    rho = sh.groupby("fdate")[["p_old", "p7"]].apply(lambda g: spearmanr(g.p_old, g.p7).correlation).dropna()
    res["before_after"] = {"shared_rows": int(len(sh)), "v1_rows_wf": int(old[(old.fdate < W.ACCEPT_FROM)].shape[0]), "old": summ(sh, "p_old"), "new_s7": summ(sh, "p7"), "new_ens": summ(sh, "p_ens"),
                           "pred_rank_rho_median": float(rho.median()), "pred_rank_rho_p10": float(rho.quantile(0.1))}
    res["before_after"]["d_ic"] = res["before_after"]["new_s7"]["ic"] - res["before_after"]["old"]["ic"]
    # seed spread
    def seed_spread(f):
        rr = []; ov = []
        for fd, g in f.groupby("fdate"):
            for i, j in ((7, 11), (7, 23), (11, 23)):
                rr.append(spearmanr(g[f"p{i}"], g[f"p{j}"]).correlation)
            tops = {s: set(prod_list(g, f"p{s}").symbol) for s in seeds}
            ov += [len(tops[i] & tops[j]) / 10 for i, j in ((7, 11), (7, 23), (11, 23))]
        return {"rank_rho_mean": float(np.nanmean(rr)), "rank_rho_p10": float(np.nanpercentile(rr, 10)), "top10_overlap_mean": float(np.mean(ov)), "top10_picks_swapped_mean": float(10 * (1 - np.mean(ov)))}
    res["seed_spread"] = {"wf_2016_25_sample": seed_spread(wf[wf.fdate.isin(np.sort(wf.fdate.unique())[::4])]), "accept_forward": seed_spread(acc)}
    ba = res["before_after"]; fw = res["accept_forward"]
    res["bars"] = {"R1_reproduce": bool(abs(ba["d_ic"]) <= 0.005 and ba["pred_rank_rho_median"] >= 0.80),
                   "R2_forward_excess_pos": bool(fw["p_ens"]["ra10_excess_pct"] > 0),
                   "R3_forward_beats_mom121": bool(fw["paired_p_ens_minus_mom121_pct"]["ci"][0] > 0)}
    json.dump(res, open(RES, "w"), indent=1, default=float); log(json.dumps(res["bars"])); log(f"wrote {RES}")

def evaluate_cikfix():
    d = load(with_feats=False); ev = d[d.y21.notna() & (d.log_dv20 >= W.FLOOR) & (d.daily == 0) & (d.fdate < W.ACCEPT_FROM)].copy()
    for nm, f in (("as_is", "xgb_A_s7"), ("cikfix", "xgb_A_cikfix_s7"), ("noearn", "xgb_A_noearn_s7")):
        ev = ev.merge(pd.read_parquet(os.path.join(OUTD, f + ".parquet")).rename(columns={"pred": nm}), on=["fdate", "symbol"], how="left")
    cols = ["as_is", "cikfix", "noearn"]; ev = ev[ev[cols].notna().all(axis=1)]; univ = ev.groupby("fdate").y21.mean(); ev["y"] = ev.y21
    L = {c: prod_list(ev, c).groupby("fdate").y.mean() for c in cols}; pc = lambda x: [float(x.mean() * 100)] + [v * 100 for v in W.boot(x, 2000)]
    out = {"prereg": "docs/prereg/C6e_2026-12-16.md", "ts": time.strftime("%Y-%m-%d %H:%M"), "rows": int(len(ev)), "dates": int(len(univ)), "universe_y_mean_pct": float(univ.mean() * 100), "lists": {}}
    for c in cols:
        x = L[c]; ic = ev.groupby("fdate")[[c, "y"]].apply(lambda g: spearmanr(g[c], g.y).correlation).dropna()
        out["lists"][c] = {"excess_pct_ci": pc(x), "h1_2016_20": pc(x[x.index.year <= 2020]), "h2_2021_25": pc(x[x.index.year >= 2021]), "ic_ci": [float(ic.mean())] + W.boot(ic, 2000)}
    out["paired_cikfix_minus_as_is"] = pc(L["cikfix"] - L["as_is"]); out["paired_cikfix_minus_noearn"] = pc(L["cikfix"] - L["noearn"])
    a = out["lists"]["cikfix"]["excess_pct_ci"]; out["PASS"] = bool(a[1] > 0 and out["paired_cikfix_minus_as_is"][0] >= -0.30)
    json.dump(out, open(os.path.join(ROOT, "results", "c6e_cikfix.json"), "w"), indent=1, default=float); log(json.dumps(out))

def evaluate_noearn():
    d = load(with_feats=False); ev = d[d.y21.notna() & (d.log_dv20 >= W.FLOOR) & (d.daily == 0) & (d.fdate < W.ACCEPT_FROM)].copy()
    for nm, f in (("a", "xgb_A_s7"), ("b", "xgb_A_noearn_s7")):
        ev = ev.merge(pd.read_parquet(os.path.join(OUTD, f + ".parquet")).rename(columns={"pred": nm}), on=["fdate", "symbol"], how="left")
    ev = ev[ev.a.notna() & ev.b.notna()].assign(y=lambda x: x.y21, raw=lambda x: x.r_o1_c21, spy=lambda x: x.spy_ret_21, mae=lambda x: x.mae_21)
    ic = {c: ev.groupby("fdate")[[c, "y"]].apply(lambda g: spearmanr(g[c], g.y).correlation).dropna() for c in ("a", "b")}
    dic = (ic["b"] - ic["a"]).dropna()
    la = prod_list(ev, "a").groupby("fdate").y.mean(); lb = prod_list(ev, "b").groupby("fdate").y.mean(); both = la.index.intersection(lb.index); dx = lb[both] - la[both]
    res = json.load(open(RES)) if os.path.exists(RES) else {}
    res["c6c_noearn"] = {"prereg": "docs/prereg/C6_2026-12-16.md", "rows": int(len(ev)), "ic_with": float(ic["a"].mean()), "ic_without": float(ic["b"].mean()), "d_ic": float(dic.mean()), "d_ic_ci": W.boot(dic, 2000),
                         "ra10_with_pct": float(la.mean() * 100), "ra10_without_pct": float(lb.mean() * 100), "d_ra10_pct": float(dx.mean() * 100), "d_ra10_ci_pct": [x * 100 for x in W.boot(dx, 2000)], "dates": int(len(both))}
    json.dump(res, open(RES, "w"), indent=1, default=float); log(json.dumps(res["c6c_noearn"]))

if __name__ == "__main__":
    if sys.argv[1] == "fit": fit(int(sys.argv[2]))
    elif sys.argv[1] == "noearn": evaluate_noearn()
    elif sys.argv[1] == "cikfix": evaluate_cikfix()
    else: evaluate()
