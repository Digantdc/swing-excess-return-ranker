#!/usr/bin/env python3
"""M-022 walk-forward harness. Label = within-date demeaned 21-session return from the next open (y21; variants y10/y42/y21_c0).
Expanding-window annual refits, OOS 2016-2025, cutoff = 1 Jan minus 90 calendar days (label purge + embargo), acceptance window
(fdate >= 2025-09-01) scored once by the model fitted through 2025-06. For every configuration, every pre-registered selection is
evaluated on floored rows (>= $10M/day): top-10 unconstrained, top-10 by score/ATR one-per-sector (PRODUCTION RULE), top-10 with
ATR <= 5%, top-5 by score/ATR. Screening: per-date rank IC (month-block CI), decile spread. Economics per entry: mean/median excess,
share negative, 5th pct, vs SPY raw and beta-adjusted, disaster-stop variant (mae_21 <= -3 ATR -> exit at -3 ATR), tranche book
(net of 0.25%, annualised by 252/H) vs SPY. Gates S1-S3/S5 pre-registered in SPEC.md. Preds saved to validation/wf_preds/<config>.parquet.
Driver: python3 code/wf_m022.py [configs...]  env: DS, WF_OUT, OOS_FROM, FORCE, DONE_MARK, LABEL"""
import json, os, sys, time, hashlib
import numpy as np, pandas as pd
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DS_PATH = os.environ.get("DS", os.path.join(ROOT, "data", "dataset_m022.parquet")); OUT = os.environ.get("WF_OUT", os.path.join(ROOT, "results", "walkforward_m022.json"))
PRED_DIR = os.path.join(ROOT, "validation", "wf_preds"); os.makedirs(PRED_DIR, exist_ok=True)
OOS_YEARS = list(range(int(os.environ.get("OOS_FROM", 2016)), 2026)); ACCEPT_FROM = "2025-09-01"; PURGE_DAYS = 90
FLOOR = float(np.log(1e7)); COST = 0.0025; SEED = 7
# log_price is the split-adjusted close, so an old value contains every later split; the other seven are blank for companies that later died
# (sp500-dashboard/docs/revalidation/VARIABLES_2026-12.md). Kept in the dataset for the scorer's context columns, never a model input.
LOOKAHEAD = ("log_price", "days_since_earn", "exp_days_to_earn", "earn_window", "earn_recent", "earn_covered", "ins_net_90", "ins_nbuy_90")
META_COLS = {"fdate", "symbol", "sector", "daily", "entry_open", "entry_gap", "matured_21", "matured_42", "n_fwd_bars", "dv20_med", "hist_days", "n_names", "mcap_pit"}
def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
_DS = {}
def load(path=DS_PATH):
    if path not in _DS:
        d = pd.read_parquet(path).sort_values(["fdate", "symbol"]).reset_index(drop=True); d["fyear"] = d.fdate.dt.year; _DS[path] = d
    return _DS[path]
def label_cols(d): return [c for c in d.columns if c.startswith(("y10", "y21", "y42", "r_o1_", "r_c0_", "ew_ret_", "spy_ret_", "mfe_", "mae_"))]
def feats_A(d):
    meta = json.load(open(os.path.join(ROOT, "results", "dataset_a_meta.json"))) if os.path.exists(os.path.join(ROOT, "results", "dataset_a_meta.json")) else None
    base = meta["features"] if meta else [c for c in d.columns if c not in META_COLS and c not in label_cols(d) and c != "fyear"]
    return [f for f in base if f in d.columns and f not in ("dv20_med", "hist_days", "n_names")]
def feats_EF(d):
    meta = json.load(open(os.path.join(ROOT, "results", "dataset_meta.json"))) if os.path.exists(os.path.join(ROOT, "results", "dataset_meta.json")) else {}
    ef = meta.get("blocks", {}).get("EF") or [c for c in d.columns if c not in META_COLS and c not in label_cols(d) and c not in feats_A(d) and c != "fyear"]
    return [f for f in ef if f in d.columns and f != "mcap_pit"]
def rank_transform(d, feats, by=("fdate",)):
    X = pd.DataFrame(index=d.index); nun = d.groupby("fdate")[feats].nunique().max(); coh = [f for f in feats if nun[f] <= 1]; cs = [f for f in feats if f not in coh]
    if cs: X[cs] = d.groupby(list(by))[cs].rank(pct=True).astype("float32")
    for f in coh:                       # date-level: expanding percentile over prior dates
        s = d.groupby("fdate")[f].first().sort_index(); vals = s.values.astype("float64"); pct = np.full(len(vals), np.nan, "float32")
        import bisect; seen = []
        for i, v in enumerate(vals):
            if len(seen) >= 30 and not np.isnan(v): pct[i] = bisect.bisect_left(seen, v) / len(seen)
            if not np.isnan(v): bisect.insort(seen, v)
        X[f] = d.fdate.map(pd.Series(pct, index=s.index)).astype("float32")
    return X[feats]
def fit_predict(kind, Xtr, ytr, gtr, Xte, cfg):
    if kind == "bench": return cfg.get("sign", 1.0) * Xte[cfg["feature"]].values.astype("float64")
    if kind == "random": return np.random.RandomState(SEED).rand(len(Xte))
    if kind == "rule": return cfg["rule"](Xte)
    if kind == "ridge":
        med = Xtr.median().fillna(0.5); m = make_pipeline(StandardScaler(), Ridge(alpha=cfg.get("alpha", 1.0))); m.fit(Xtr.fillna(med).fillna(0.5), ytr); return m.predict(Xte.fillna(med).fillna(0.5))
    if kind == "xgb_reg":
        from xgboost import XGBRegressor
        m = XGBRegressor(n_estimators=cfg.get("n_estimators", 500), max_depth=cfg.get("depth", 4), learning_rate=0.03, subsample=0.8, colsample_bytree=0.6, min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=8, random_state=cfg.get("seed", SEED), objective="reg:pseudohubererror")
        m.fit(Xtr, ytr); return m.predict(Xte)
    if kind == "xgbrank":
        from xgboost import XGBRanker
        rel = np.clip((pd.Series(ytr).groupby(gtr).rank(pct=True).values * 5).astype(int), 0, 4); order = np.argsort(gtr, kind="stable")
        _, sizes = np.unique(gtr[order], return_counts=True)
        m = XGBRanker(objective="rank:ndcg", lambdarank_pair_method="topk", lambdarank_num_pair_per_sample=8, n_estimators=400, max_depth=4, learning_rate=0.05, subsample=0.8, colsample_bytree=0.6, min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=8, random_state=SEED)
        m.fit(Xtr.iloc[order], rel[order], group=sizes); return m.predict(Xte)
    raise ValueError(kind)
def boot(per, nb=400):
    per = per.dropna()
    if len(per) < 10: return [float("nan"), float("nan")]
    mo = per.index.to_period("M"); g = [per[mo == m].values for m in mo.unique()]; rng = np.random.RandomState(SEED); b = []
    for _ in range(nb): pick = rng.randint(0, len(g), len(g)); b.append(np.concatenate([g[i] for i in pick]).mean())
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
def selections(f, H):
    """f: floored rows of one era with pred, y, raw, spy, atr, beta, sector, mae. Returns {selection: metrics}."""
    out = {}
    f = f.copy(); f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
    def pick(df, col, k, one_per_sector=False):
        d = df.sort_values(["fdate", col], ascending=[True, False])
        if one_per_sector: d = d.groupby("fdate", group_keys=False).apply(lambda g: g.drop_duplicates("sector").head(k))
        else: d = d.groupby("fdate", group_keys=False).head(k)
        return d
    sels = {"top10": pick(f, "pred", 10), "top10_ra_sector": pick(f, "ra", 10, True), "top10_atr5": pick(f[f.atr_pct14 <= 0.05], "pred", 10), "top5_ra_sector": pick(f, "ra", 5, True)}
    ann = 252.0 / H
    for name, top in sels.items():
        stop_ret = np.where(top.mae <= -3 * top.atr_pct14, -3 * top.atr_pct14, top.raw)
        top = top.assign(vs=top.raw - top.spy, vsb=top.raw - top.beta_63.clip(0, 3).fillna(1) * top.spy, stopped=stop_ret)
        pdm = top.groupby("fdate").agg(ex=("y", "mean"), med=("y", "median"), raw=("raw", "mean"), spy=("spy", "first"), vs=("vs", "mean"), vsb=("vsb", "mean"), st=("stopped", "mean"), atr=("atr_pct14", "median"), n=("y", "size"))
        yrs = pdm.groupby(pdm.index.year).vs.mean()
        net = pdm.raw - COST; spyt = pdm.spy
        out[name] = {"dates": int(len(pdm)), "n_per_date": float(pdm.n.mean()), "excess_mean_pct": float(pdm.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in boot(pdm.ex)], "excess_median_pct": float(pdm.med.median() * 100),
                     "share_neg": float((top.y < 0).mean()), "p05_pct": float(top.y.quantile(0.05) * 100), "p95_pct": float(top.y.quantile(0.95) * 100), "median_atr_pct": float(pdm.atr.median() * 100),
                     "vs_spy_pct": float(pdm.vs.mean() * 100), "vs_spy_ci_pct": [x * 100 for x in boot(pdm.vs)], "vs_spy_beta_adj_pct": float(pdm.vsb.mean() * 100), "years_vs_spy_pos": int((yrs > 0).sum()), "n_years": int(len(yrs)),
                     "book_ann_net_pct": float(net.mean() * ann * 100), "spy_ann_pct": float(spyt.mean() * ann * 100) if spyt.notna().any() else None,
                     "book_sharpe_tranche": float(net.mean() / net.std() * np.sqrt(ann)) if net.std() > 0 else None, "spy_sharpe_tranche": float(spyt.mean() / spyt.std() * np.sqrt(ann)) if spyt.notna().sum() > 10 and spyt.std() > 0 else None,
                     "stop3atr_mean_pct": float(pdm.st.mean() * 100), "stop3atr_net_ann_pct": float((pdm.st - COST).mean() * ann * 100)}
    return out
def screening(f):
    ic = f.groupby("fdate")[["pred", "y"]].apply(lambda g: spearmanr(g.pred, g.y).correlation if len(g) > 30 else np.nan).dropna()
    f = f.assign(dec=f.groupby("fdate").pred.transform(lambda s: pd.qcut(s.rank(method="first"), 10, labels=False)))
    dec = f.groupby("dec").y.mean()
    return {"ic_mean": float(ic.mean()), "ic_ci": boot(ic), "ic_std": float(ic.std()), "icir": float(ic.mean() / max(ic.std(), 1e-9)), "ic_pos_share": float((ic > 0).mean()), "dates": int(len(ic)), "d10_minus_d1_pct": float((dec.iloc[-1] - dec.iloc[0]) * 100), "deciles_pct": [round(x * 100, 3) for x in dec.tolist()]}
def evaluate(sub, pred, H):
    f = sub.assign(pred=pred); f = f[f.y.notna() & (f.log_dv20 >= FLOOR)]
    return {"screen": screening(f), "sel": selections(f, H)}
def run_config(name, cfg):
    d = load(cfg.get("dataset", DS_PATH)); feats = cfg["feats"]; kind = cfg["kind"]; lab = cfg.get("label", "y21"); H = int("".join(ch for ch in lab.split("_")[0] if ch.isdigit()))
    raw = {"y21": "r_o1_c21", "y10": "r_o1_c10", "y42": "r_o1_c42", "y21_c0": "r_c0_c21"}[lab]; spy = f"spy_ret_{H}"
    X = rank_transform(d, feats, by=("fdate", "sector") if cfg.get("sector_neutral") else ("fdate",)) if cfg.get("ranks", True) else d[feats].astype("float32")
    ev = pd.DataFrame({"fdate": d.fdate, "symbol": d.symbol, "sector": d.sector, "y": d[lab], "raw": d[raw], "spy": d[spy] if spy in d else np.nan, "atr_pct14": d.atr_pct14, "beta_63": d.beta_63, "log_dv20": d.log_dv20, "mae": d.mae_21, "daily": d.daily})
    mat = (d[f"matured_{21 if H <= 21 else 42}"] == 1) & d[lab].notna(); train_from = pd.Timestamp(cfg.get("train_from", "1900-01-01"))
    preds = pd.Series(np.nan, index=d.index); folds = {}
    def fold(test, cutoff, tag):
        tr = mat & (d.fdate <= cutoff) & (d.fdate >= train_from) & (d.daily == 0); itr = np.where(tr)[0]; ite = np.where(test & d[lab].notna())[0]
        if len(ite) == 0: return
        t1 = time.time(); p = fit_predict(kind, X.iloc[itr], np.clip(ev.y.values[itr], -0.5, 0.5), d.fdate.values[itr], X.iloc[ite], cfg); preds.iloc[ite] = p
        m = evaluate(ev.iloc[ite].reset_index(drop=True), np.asarray(p, "float64"), H); m["n_train"] = int(len(itr)); m["n_test"] = int(len(ite)); m["cutoff"] = str(cutoff.date()); m["secs"] = round(time.time() - t1, 1); folds[tag] = m
        s = m["screen"]; r = m["sel"]["top10_ra_sector"]
        log(f"  {name} {tag}: IC {s['ic_mean']:+.4f} (pos {s['ic_pos_share']:.2f}) | ra-top10 excess {r['excess_mean_pct']:+.2f}% med {r['excess_median_pct']:+.2f}% vsSPY {r['vs_spy_pct']:+.2f}% | top10 excess {m['sel']['top10']['excess_mean_pct']:+.2f}% ({m['secs']}s)")
    for Y in OOS_YEARS: fold((d.fyear == Y) & (d.daily == 0) & (d.fdate < ACCEPT_FROM), pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=PURGE_DAYS), str(Y))
    fold(d.fdate >= ACCEPT_FROM, pd.Timestamp(ACCEPT_FROM) - pd.Timedelta(days=PURGE_DAYS), "accept")
    oos = preds.notna() & (d.fdate < ACCEPT_FROM) & (d.daily == 0); pooled = evaluate(ev[oos].reset_index(drop=True), preds[oos].values, H)
    yrs = [str(y) for y in OOS_YEARS if str(y) in folds]; s = pooled["screen"]; r = pooled["sel"]["top10_ra_sector"]; a = folds.get("accept", {}).get("sel", {}).get("top10_ra_sector", {})
    gates = {"S1_ic": bool(s["ic_mean"] >= 0.03 and s["ic_ci"][0] > 0 and sum(folds[y]["screen"]["ic_mean"] > 0 for y in yrs) >= 7), "S1_ic_years_pos": int(sum(folds[y]["screen"]["ic_mean"] > 0 for y in yrs)),
             "S2_excess": bool(r["excess_mean_pct"] >= 0.8 and r["excess_ci_pct"][0] > 0), "S3_book": bool(r["vs_spy_ci_pct"][0] > 0 and r["years_vs_spy_pos"] >= 6), "S5_accept_same_sign": bool(a.get("excess_mean_pct", -1) > 0 and a.get("vs_spy_pct", -1) > 0)}
    keep = preds.notna()
    pd.DataFrame({"fdate": d.fdate[keep], "symbol": d.symbol[keep], "pred": preds[keep].astype("float32")}).to_parquet(os.path.join(PRED_DIR, f"{name}.parquet"), index=False)
    return {"config": {k: v for k, v in cfg.items() if k not in ("feats", "rule")}, "n_feats": len(feats), "label": lab, "folds": folds, "pooled": pooled, "gates": gates, "ts": time.strftime("%Y-%m-%d %H:%M"), "feats_hash": hashlib.md5(",".join(feats).encode()).hexdigest()[:8]}
def configs(d):
    A = feats_A(d); EF = feats_EF(d); AEF = A + EF
    try: CORE31 = [f for f in json.load(open(os.path.join(ROOT, "results", "feature_audit_m022.json")))["recommendation"]["core_set"] if f in d.columns]
    except Exception: CORE31 = ["atr_pct14", "log_dv20", "beta_63", "idio_vol_63", "log_price", "hist_days", "ew_r_63d", "vix_pct_252", "sec_rs_21d", "earn_covered", "exp_days_to_earn", "overnight_63", "overnight_21", "ins_net_90", "bbw_pct", "dv_ratio_5_60", "days_since_maxvol_63", "r_5d", "r_2d", "earn_recent", "log_mcap_pit", "buyback_ttm", "abn_vol_ear", "fund_covered", "sbc_mcap", "share_chg_yoy", "sue", "rev_yoy_q", "cfo_yield", "agreement_8k_90", "fin_8k_90"]
    CORE31 = [f for f in CORE31 if f in d.columns]
    def rule_m011(X): return np.where((X["px_52wh"] >= -0.08) & (X["atr_pct14"] >= 0.05) & (X["px_sma50"] > 0), X["rs_1m"].values, -1.0)
    C = {"bench_random": dict(kind="random", feats=["atr_pct14"], ranks=False), "bench_atr": dict(kind="bench", feats=["atr_pct14"], feature="atr_pct14", ranks=False),
         "bench_rev1m": dict(kind="bench", feats=["r_21d"], feature="r_21d", sign=-1.0, ranks=False), "bench_mom121": dict(kind="bench", feats=["r_12_1"], feature="r_12_1", ranks=False),
         "bench_resid": dict(kind="bench", feats=["resid_mom_6_1"], feature="resid_mom_6_1", ranks=False), "bench_ear": dict(kind="bench", feats=["ear"], feature="ear", ranks=False),
         "bench_sue": dict(kind="bench", feats=["sue"], feature="sue", ranks=False), "bench_insider": dict(kind="bench", feats=["ins_net_90"], feature="ins_net_90", ranks=False),
         "bench_overnight": dict(kind="bench", feats=["overnight_21"], feature="overnight_21", ranks=False), "rule_m011_mom": dict(kind="rule", feats=["px_52wh", "atr_pct14", "px_sma50", "rs_1m"], rule=rule_m011, ranks=False),
         "xgb_A": dict(kind="xgb_reg", feats=A), "xgb_AEF": dict(kind="xgb_reg", feats=AEF), "xgb_EF": dict(kind="xgb_reg", feats=EF), "ridge_AEF": dict(kind="ridge", feats=AEF),
         "xgbrank_AEF": dict(kind="xgbrank", feats=AEF), "xgb_AEF_secneutral": dict(kind="xgb_reg", feats=AEF, sector_neutral=True),
         "xgb_AEF_y10": dict(kind="xgb_reg", feats=AEF, label="y10"), "xgb_AEF_y42": dict(kind="xgb_reg", feats=AEF, label="y42"), "xgb_AEF_c0": dict(kind="xgb_reg", feats=AEF, label="y21_c0"),
         "xgb_AEF_from2009": dict(kind="xgb_reg", feats=AEF, train_from="2009-01-01"), "xgb_AEF_from2016": dict(kind="xgb_reg", feats=AEF, train_from="2016-01-01"),
         # ---- chain 2 (added after Lane F2, 2026-09-09 16:10, before any chain-2 result): parsimony core and the XBRL-era window
         "xgb_core31": dict(kind="xgb_reg", feats=CORE31), "xgb_core31_from2011": dict(kind="xgb_reg", feats=CORE31, train_from="2011-01-01"), "ridge_core31": dict(kind="ridge", feats=CORE31),
         "xgb_AEF_from2011": dict(kind="xgb_reg", feats=AEF, train_from="2011-01-01"), "xgbrank_core31": dict(kind="xgbrank", feats=CORE31),
         "xgb_AEF_seed11": dict(kind="xgb_reg", feats=AEF, seed=11), "xgb_AEF_seed23": dict(kind="xgb_reg", feats=AEF, seed=23), "xgb_AEF_deep6": dict(kind="xgb_reg", feats=AEF, depth=6), "xgb_AEF_1000t": dict(kind="xgb_reg", feats=AEF, n_estimators=1000),
         # ---- served since 2026-12-23 (VAR1): block A without the inputs that carry the future
         "xgb_A86": dict(kind="xgb_reg", feats=[f for f in A if f not in LOOKAHEAD])}
    return C
def main():
    d = load(); C = configs(d); names = sys.argv[1:] or list(C); res = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n in names:
        if n in res and not os.environ.get("FORCE"): log(f"skip {n}"); continue
        log(f"=== {n} ===")
        try: r = run_config(n, C[n])
        except Exception as e:
            import traceback; log(f"FAILED {n}: {e}\n{traceback.format_exc()[-1200:]}"); continue
        res[n] = r; json.dump(res, open(OUT, "w"), indent=1, default=str)
        with open(os.path.join(ROOT, "results", "trial_ledger.jsonl"), "a") as f: f.write(json.dumps({"config": n, "cfg": r["config"], "n_feats": r["n_feats"], "label": r["label"], "pooled_ic": r["pooled"]["screen"]["ic_mean"], "ra_top10_excess": r["pooled"]["sel"]["top10_ra_sector"]["excess_mean_pct"], "gates": r["gates"], "ts": r["ts"]}) + "\n")
        s = r["pooled"]["screen"]; ra = r["pooled"]["sel"]["top10_ra_sector"]
        log(f"{n}: pooled IC {s['ic_mean']:+.4f} CI {np.round(s['ic_ci'], 4)} | ra-top10 excess {ra['excess_mean_pct']:+.2f}% CI {np.round(ra['excess_ci_pct'], 2)} med {ra['excess_median_pct']:+.2f}% vsSPY {ra['vs_spy_pct']:+.2f}% yrs {ra['years_vs_spy_pos']}/{ra['n_years']} | gates {r['gates']}")
    open(os.path.join(ROOT, "state", os.environ.get("DONE_MARK", "WF_DONE")), "w").write(time.strftime("%Y-%m-%d %H:%M")); log("all done")
if __name__ == "__main__": main()
