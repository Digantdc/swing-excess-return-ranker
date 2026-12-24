#!/usr/bin/env python3
"""M-022 v2 — global walk-forward harness (SPEC §4.2). Dataset data/dataset_global.parquet (features pre-ranked as f_*; eval columns raw).
Folds: expanding annual refits, OOS 2019–2025 (cutoff = 1 Jan − 90 days: 21-session purge + embargo), acceptance fdate >= 2025-09-01
scored once by the model fitted through 2025-06-03. Configs (pre-registered): benchmarks, G_transfer_US, G_pooled, G_pooled_exUS,
G_pooled_hl4, G_pooled_mkcat, G_ridge_pooled, G_pm_<market> (7 big markets). Per market on floored rows (US $10M/$5; others USD 5M/$1):
per-date rank IC (month-block CI), decile spread, top-10 by score/ATR one per sector (production), top-10 unconstrained, top-5;
pooled = mean of per-(market, date) ICs over non-US markets. Gates S1g/S2g/S5g + status per SPEC §4.2.
Driver: python3 code/wf_global.py [configs...]   env: WF_OUT, FORCE, DONE_MARK, QUICK=1 (2 folds, 30 trees), DS"""
import json, os, sys, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DS = os.environ.get("DS", os.path.join(ROOT, "data", "dataset_global.parquet")); OUT = os.environ.get("WF_OUT", os.path.join(ROOT, "results", "walkforward_global.json"))
PRED_DIR = os.path.join(ROOT, "validation", "global_preds"); os.makedirs(PRED_DIR, exist_ok=True)
QUICK = bool(os.environ.get("QUICK")); OOS_YEARS = [2024, 2025] if QUICK else list(range(2019, 2026)); ACCEPT = pd.Timestamp("2025-09-01"); PURGE = pd.Timedelta(days=90)
COST = 0.0025; SEED = 7; H = 21; BIG7 = ["China", "Japan", "India", "Hong Kong", "Taiwan", "Korea", "Canada"]; NJOBS = int(os.environ.get("NJOBS", 6))
def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
META = json.load(open(os.path.join(ROOT, "results", "global", "dataset_global_meta.json"))); FEATS = META["features"]
LOOKAHEAD = ["f_log_price"]   # 2026-12-23: the split-adjusted price level carries every later split; it stays in the dataset and never reaches a served fit (docs/CHG_M-022_2026-12-23_nonus_price.md)
_D = {}
def load(since=None):
    """Every row by default (walk-forward, refits). since=<date>: only rows with fdate >= since (the daily scorer needs just the latest sessions)."""
    key = "d" if since is None else f"d_since_{pd.Timestamp(since).date()}"
    if key not in _D:
        cols = ["fdate", "symbol", "sector", "market", "mkt_code", "fyear", "daily", "y21", "r_o1_c21", "ew_ret_21", "idx_ret_21", "mae_21", "matured_21", "atr_pct14", "beta_63", "dv20_usd", "close_usd", "r_12_1", "resid_mom_6_1"] + FEATS
        flt = None if since is None else [("fdate", ">=", pd.Timestamp(since))]
        d = pd.read_parquet(DS, columns=cols, filters=flt).sort_values(["market", "fdate", "symbol"]).reset_index(drop=True)
        d["floored"] = np.where(d.market == "US", (d.dv20_usd >= 1e7) & (d.close_usd >= 5), (d.dv20_usd >= 5e6) & (d.close_usd >= 1))
        d["f_mkt_code"] = (d.mkt_code / 30.0).astype("float32"); _D[key] = d; log(f"loaded {len(d):,} rows, {d.market.nunique()} markets" + ("" if since is None else f" (fdate >= {pd.Timestamp(since).date()})"))
    return _D[key]
def boot(per, nb=400, key=None):
    """month-block bootstrap of the mean of a Series indexed by fdate (blocks = calendar months; rows from several markets share a block)."""
    per = per.dropna()
    if len(per) < 10: return [float("nan"), float("nan")]
    mo = (key if key is not None else per.index).to_period("M"); groups = [per.values[mo == m] for m in mo.unique()]; rng = np.random.RandomState(SEED); b = []
    for _ in range(nb): pick = rng.randint(0, len(groups), len(groups)); b.append(np.concatenate([groups[i] for i in pick]).mean())
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
def fit_predict(kind, Xtr, ytr, wtr, Xte, cfg):
    if kind == "bench": return cfg["sign"] * Xte[cfg["feature"]].values.astype("float64")
    if kind == "random": return np.random.RandomState(SEED).rand(len(Xte))
    if kind == "ridge":
        from sklearn.linear_model import Ridge; from sklearn.preprocessing import StandardScaler; from sklearn.pipeline import make_pipeline
        med = Xtr.median().fillna(0.5); m = make_pipeline(StandardScaler(), Ridge(alpha=1.0)); m.fit(Xtr.fillna(med).fillna(0.5), ytr); return m.predict(Xte.fillna(med).fillna(0.5))
    if kind == "xgb_reg":
        from xgboost import XGBRegressor
        m = XGBRegressor(n_estimators=30 if QUICK else cfg.get("n_estimators", 500), max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.6, min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=NJOBS, random_state=cfg.get("seed", SEED), objective="reg:pseudohubererror")
        m.fit(Xtr, ytr, sample_weight=wtr); return m.predict(Xte)
    raise ValueError(kind)
def group_ic(f):
    """per-(market, fdate) Spearman IC of pred vs y, vectorised: Pearson of within-group ranks."""
    g = f.groupby(["market", "fdate"], sort=False); rp = g.pred.rank(); ry = g.y.rank(); n = g.pred.transform("size")
    t = pd.DataFrame({"market": f.market, "fdate": f.fdate, "rp": rp, "ry": ry, "n": n}); t = t[t.n > 30]
    g = t.groupby(["market", "fdate"], sort=False); mp, my = g.rp.transform("mean"), g.ry.transform("mean")
    t["cov"] = (t.rp - mp) * (t.ry - my); t["vp"] = (t.rp - mp) ** 2; t["vy"] = (t.ry - my) ** 2
    a = t.groupby(["market", "fdate"])[["cov", "vp", "vy"]].sum(); ic = a["cov"] / np.sqrt(a.vp * a.vy)
    return ic.rename("ic").reset_index()
def screening(ic, f):
    s = ic.set_index("fdate").ic; yrs = s.groupby(s.index.year).mean()
    f = f.assign(dec=f.groupby(["market", "fdate"]).pred.transform(lambda x: pd.qcut(x.rank(method="first"), 10, labels=False) if len(x) >= 40 else np.nan)); dec = f.groupby("dec").y.mean()
    return {"ic_mean": float(s.mean()), "ic_ci": boot(s), "ic_std": float(s.std()), "icir": float(s.mean() / max(s.std(), 1e-9)), "ic_pos_share": float((s > 0).mean()), "dates": int(len(s)),
            "ic_by_year": {str(k): round(float(v), 4) for k, v in yrs.items()}, "ic_years_pos": int((yrs > 0).sum()), "n_years": int(len(yrs)), "d10_minus_d1_pct": float((dec.iloc[-1] - dec.iloc[0]) * 100) if len(dec) >= 2 else None}
def pick(df, col, k, one_per_sector):
    d = df.sort_values(["market", "fdate", col], ascending=[True, True, False])
    if one_per_sector: d = d.drop_duplicates(["market", "fdate", "sector"])
    return d[d.groupby(["market", "fdate"]).cumcount() < k]
def selections(f):
    f = f.assign(ra=f.pred / f.atr_pct14.clip(lower=0.01)); out = {}
    for name, top in {"top10_ra_sector": pick(f, "ra", 10, True), "top10": pick(f, "pred", 10, False), "top5_ra_sector": pick(f, "ra", 5, True)}.items():
        stop = np.where(top.mae <= -3 * top.atr_pct14, -3 * top.atr_pct14, top.raw); top = top.assign(vs=top.raw - top.idx, st=stop)
        p = top.groupby(["market", "fdate"]).agg(ex=("y", "mean"), med=("y", "median"), raw=("raw", "mean"), vs=("vs", "mean"), st=("st", "mean"), atr=("atr_pct14", "median"), n=("y", "size")).reset_index().set_index("fdate")
        yrs = p.groupby(p.index.year).ex.mean(); net = p.raw - COST
        out[name] = {"dates": int(len(p)), "n_per_date": float(p.n.mean()), "excess_mean_pct": float(p.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in boot(p.ex)], "excess_median_pct": float(p.med.median() * 100),
                     "share_neg": float((top.y < 0).mean()), "p05_pct": float(top.y.quantile(0.05) * 100), "p95_pct": float(top.y.quantile(0.95) * 100), "median_atr_pct": float(p.atr.median() * 100),
                     "years_excess_pos": int((yrs > 0).sum()), "n_years": int(len(yrs)), "vs_index_pct": float(p.vs.mean() * 100) if p.vs.notna().any() else None, "vs_index_ci_pct": [x * 100 for x in boot(p.vs)] if p.vs.notna().sum() > 10 else None,
                     "raw_mean_pct": float(p.raw.mean() * 100), "book_ann_net_pct": float(net.mean() * 252 / H * 100), "book_sharpe_tranche": float(net.mean() / net.std() * np.sqrt(252 / H)) if net.std() > 0 else None, "stop3atr_mean_pct": float(p.st.mean() * 100)}
    return out
def evaluate(f):
    """f: rows with pred/y/raw/idx/atr/mae/sector/market/fdate/floored. Returns per-market + pooled metrics on floored rows."""
    f = f[f.floored & f.y.notna()]; res = {"per_market": {}, "pooled": {}}
    ic_all = group_ic(f); names = f.groupby(["market", "fdate"]).size()
    for mk, sub in f.groupby("market"):
        icm = ic_all[ic_all.market == mk]
        if len(icm) < 5: continue
        res["per_market"][mk] = {"screen": screening(icm, sub), "sel": selections(sub), "names_per_date_median": float(names.loc[mk].median()), "rows": int(len(sub))}
    nonus = ic_all[ic_all.market != "US"].set_index("fdate").ic.sort_index()
    res["pooled"] = {"ic_mean_nonus": float(nonus.mean()) if len(nonus) else None, "ic_ci_nonus": boot(nonus) if len(nonus) else None, "ic_mean_all": float(ic_all.ic.mean()), "n_market_dates_nonus": int(len(nonus)),
                     "ic_by_market": {k: round(float(v), 4) for k, v in ic_all.groupby("market").ic.mean().items()}}
    ex = pd.concat([pd.Series(v["sel"]["top10_ra_sector"]["excess_mean_pct"], index=[k]) for k, v in res["per_market"].items() if k != "US"]) if len(res["per_market"]) > 1 else pd.Series(dtype=float)
    res["pooled"]["lists_excess_nonus_mean_pct"] = float(ex.mean()) if len(ex) else None
    return res
def gates(pooled, accept):
    """SPEC §4.2 gates. S1g year leg is ABSOLUTE (>= 5 years, F-V3-16 fix — a short-history market cannot pass on 3/3); S5g is read as
    'acceptance excess positive' (the v1 S5 implementation; the literal 'same sign' would pass a negative-negative pair, which is not the
    gate's intent — recorded in SPEC §4.4). Markets with no IC-usable (market, date) cell (fewer than 31 floored names) are carried
    explicitly as NOT MEASURABLE (F-V3-02) rather than omitted."""
    g = {}
    for mk, r in pooled["per_market"].items():
        s = r["screen"]; ra = r["sel"]["top10_ra_sector"]; a = accept.get("per_market", {}).get(mk, {}).get("sel", {}).get("top10_ra_sector", {})
        S1 = bool(s["ic_mean"] >= 0.02 and s["ic_ci"][0] > 0 and s["ic_years_pos"] >= 5); S2 = bool(ra["excess_mean_pct"] >= 0.8 and ra["excess_ci_pct"][0] > 0); S5 = bool(a.get("excess_mean_pct", -1) > 0)
        status = "COVERED" if (S1 and S2 and r["names_per_date_median"] >= 60) else ("SIGNAL-ONLY" if S1 else "NOT FIT")
        g[mk] = {"S1g": S1, "S2g": S2, "S5g": S5, "names_per_date_median": r["names_per_date_median"], "status": status}
    for mk in META["market_codes"]:
        if mk not in g and mk != "US_dash": g[mk] = {"S1g": False, "S2g": False, "S5g": False, "names_per_date_median": None, "status": "NOT MEASURABLE", "reason": "no (market, date) cell with more than 30 floored names — IC undefined"}
    return g
def run_config(name, cfg):
    d = load(); kind = cfg["kind"]; feats = cfg.get("feats", FEATS); trm = cfg.get("train_markets"); tem = cfg.get("test_markets")
    X = d[feats] if kind in ("xgb_reg", "ridge") else None
    ev = pd.DataFrame({"fdate": d.fdate, "market": d.market, "symbol": d.symbol, "sector": d.sector, "y": d.y21, "raw": d.r_o1_c21, "idx": d.idx_ret_21, "atr_pct14": d.atr_pct14, "mae": d.mae_21, "floored": d.floored, "daily": d.daily})
    mat = (d.matured_21 == 1) & d.y21.notna(); intr = d.market.isin(trm) if trm else pd.Series(True, index=d.index); inte = d.market.isin(tem) if tem else pd.Series(True, index=d.index)
    preds = pd.Series(np.nan, index=d.index, dtype="float32"); folds = {}
    def fold(test, cutoff, tag):
        tr = mat & (d.fdate <= cutoff) & (d.daily == 0) & intr; itr = np.where(tr)[0]; ite = np.where(test & inte & d.y21.notna())[0]
        if len(ite) == 0 or (kind in ("xgb_reg", "ridge") and len(itr) < 1000): return
        t1 = time.time(); w = None
        if cfg.get("half_life"): w = np.power(0.5, ((cutoff - d.fdate.iloc[itr]).dt.days.values / 365.25) / cfg["half_life"]).astype("float32")
        p = fit_predict(kind, X.iloc[itr] if X is not None else None, np.clip(ev.y.values[itr], -0.5, 0.5) if X is not None else None, w, (X.iloc[ite] if X is not None else d.iloc[ite]), cfg); preds.iloc[ite] = p
        m = evaluate(ev.iloc[ite].assign(pred=np.asarray(p, "float64"))); m.update({"n_train": int(len(itr)), "n_test": int(len(ite)), "cutoff": str(cutoff.date()), "secs": round(time.time() - t1, 1)}); folds[tag] = m
        pm = m["per_market"]; log(f"  {name} {tag}: nonUS IC {m['pooled']['ic_mean_nonus'] if m['pooled']['ic_mean_nonus'] is None else round(m['pooled']['ic_mean_nonus'], 4)} | " + " ".join(f"{k[:5]}:{v['screen']['ic_mean']:+.3f}/{v['sel']['top10_ra_sector']['excess_mean_pct']:+.1f}" for k, v in list(pm.items())[:12]) + f" ({m['secs']}s)")
    for Y in OOS_YEARS: fold((d.fyear == Y) & (d.daily == 0) & (d.fdate < ACCEPT), pd.Timestamp(f"{Y}-01-01") - PURGE, str(Y))
    fold(d.fdate >= ACCEPT, ACCEPT - PURGE, "accept")
    oos = preds.notna() & (d.fdate < ACCEPT) & (d.daily == 0); pooled = evaluate(ev[oos].assign(pred=preds[oos].astype("float64").values)) if oos.any() else {"per_market": {}, "pooled": {}}
    keep = preds.notna(); pd.DataFrame({"fdate": d.fdate[keep], "market": d.market[keep], "symbol": d.symbol[keep], "pred": preds[keep]}).to_parquet(os.path.join(PRED_DIR, f"{name}.parquet"), index=False)
    return {"config": {k: v for k, v in cfg.items() if k != "feats"}, "n_feats": len(feats), "folds": folds, "pooled": pooled, "gates": gates(pooled, folds.get("accept", {})), "ts": time.strftime("%Y-%m-%d %H:%M"), "quick": QUICK}
def configs():
    C = {"G_bench_random": dict(kind="random"), "G_bench_atr": dict(kind="bench", feature="atr_pct14", sign=1.0), "G_bench_rev1m": dict(kind="bench", feature="f_r_21d", sign=-1.0), "G_bench_mom121": dict(kind="bench", feature="r_12_1", sign=1.0), "G_bench_resid": dict(kind="bench", feature="resid_mom_6_1", sign=1.0),
         "G_ridge_pooled": dict(kind="ridge"), "G_transfer_US": dict(kind="xgb_reg", train_markets=["US"]), "G_pooled": dict(kind="xgb_reg"), "G_pooled_exUS": dict(kind="xgb_reg", train_markets=[m for m in META["market_codes"] if m != "US"]),
         "G_pooled_hl4": dict(kind="xgb_reg", half_life=4.0), "G_pooled_mkcat": dict(kind="xgb_reg", feats=FEATS + ["f_mkt_code"]),
         "G_pooled_noP": dict(kind="xgb_reg", feats=[f for f in FEATS if f not in LOOKAHEAD])}
    for m in BIG7: C[f"G_pm_{m.replace(' ', '_')}"] = dict(kind="xgb_reg", train_markets=[m], test_markets=[m])
    return C
def main():
    C = configs(); names = sys.argv[1:] or list(C); res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n in names:
        if n in res and not os.environ.get("FORCE"): log(f"skip {n}"); continue
        log(f"=== {n} ===")
        try: r = run_config(n, C[n])
        except Exception as e:
            import traceback; log(f"FAILED {n}: {e}\n{traceback.format_exc()[-1500:]}"); continue
        res[n] = r; json.dump(res, open(OUT, "w"), indent=1, default=str)
        with open(os.path.join(ROOT, "results", "global", "trial_ledger.jsonl"), "a") as f: f.write(json.dumps({"config": n, "cfg": r["config"], "pooled_nonus_ic": r["pooled"]["pooled"].get("ic_mean_nonus"), "status": {k: v["status"] for k, v in r["gates"].items()}, "ts": r["ts"], "quick": QUICK}) + "\n")
        p = r["pooled"]["pooled"]; log(f"{n}: pooled non-US IC {p.get('ic_mean_nonus')} CI {p.get('ic_ci_nonus')} | by market {p.get('ic_by_market')} | status { {k: v['status'] for k, v in r['gates'].items()} }")
    open(os.path.join(ROOT, "state", os.environ.get("DONE_MARK", "GLOBAL_WF_DONE")), "w").write(time.strftime("%Y-%m-%d %H:%M")); log("all done")
if __name__ == "__main__": main()
