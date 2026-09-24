#!/usr/bin/env python3
"""M-022 v2 — US challengers (SPEC §4.1), identical folds to v1. Incumbent = xgb_A.

Reuses code/wf_m022.py as a library (W.load semantics, W.rank_transform, W.feats_A, W.feats_EF, W.boot, W.screening);
wf_m022.py is NEVER edited or monkey-patched.

Configs (all pre-registered in SPEC §4.1):
  retrains  xgb_A_hl4, xgb_AEF_hl4, xgb_A_hl8  (sample weight 0.5^(age_years/HL), age = fold cutoff - fdate)
            xgb_A_seed11, xgb_A_seed23         (components of xgb_A_3seed)
  derived   xgb_A_3seed  = mean of raw xgb_A preds at seeds 7/11/23 (seed 7 = saved v1 xgb_A)
            ens_A_AEF    = mean within-date pct-rank of {xgb_A, xgb_AEF}
            ens_5        = mean within-date pct-rank of {xgb_A, xgb_AEF, ridge_AEF, xgb_AEF_y42, xgb_AEF_y10}
            xgb_A_mom    = 0.5*rank(xgb_A pred) + 0.5*rank(r_12_1) within date
Selection rules for EVERY config incl. the incumbent: top10_ra_sector (production), top10_ra_margin, top10_rankblend,
top10_ra_floor100, top5_ra_sector.  Hedged expression per config x rule.  Paired month-block bootstrap CIs vs xgb_A.
Turnover on the daily era (daily==1, fdate >= 2025-09-01).

Usage:  python3 code/wf_m022_v2.py repro
        python3 code/wf_m022_v2.py train <config> [...]
        python3 code/wf_m022_v2.py eval
"""
import gc, json, os, sys, time
import numpy as np, pandas as pd
from scipy.stats import spearmanr

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import wf_m022 as W                                     # library only - never edited

DS_PATH   = os.environ.get("DS", os.path.join(ROOT, "data", "dataset_m022.parquet"))
PRED_DIR  = os.environ.get("PRED_DIR", os.path.join(ROOT, "validation", "wf_preds"))
SCRATCH   = os.environ.get("SCRATCH", os.path.join(ROOT, "state", "scratch"))
OUT       = os.environ.get("WF2_OUT", os.path.join(ROOT, "results", "walkforward_m022_v2.json"))
V1_JSON   = os.path.join(ROOT, "results", "walkforward_m022.json")
ACCEPT_FROM = "2025-09-01"; PURGE_DAYS = 90
OOS_YEARS = [int(y) for y in os.environ["OOS_YEARS"].split(",")] if os.environ.get("OOS_YEARS") else list(range(2016, 2026))
FLOOR = float(np.log(1e7)); FLOOR100 = float(np.log(1e8)); COST = 0.0025; HEDGE_COST = 0.0005
H = 21; LAB = "y21"; RAWC = "r_o1_c21"; SPYC = "spy_ret_21"; NSLOT = 4
EVAL_COLS = ["fdate", "symbol", "sector", "daily", LAB, RAWC, SPYC, "atr_pct14", "beta_63", "log_dv20", "mae_21", "r_12_1"]
RULES = ["top10_ra_sector", "top10_ra_margin", "top10_rankblend", "top10_ra_floor100", "top5_ra_sector"]
PROD = "top10_ra_sector"

RETRAIN = {                                             # SPEC §4.1
    "xgb_A_hl4":    dict(feats="A",   hl=4.0, role="challenger", spec="recency decay, half-life 4y"),
    "xgb_AEF_hl4":  dict(feats="AEF", hl=4.0, role="challenger", spec="recency decay on A+E+F, half-life 4y"),
    "xgb_A_hl8":    dict(feats="A",   hl=8.0, role="challenger", spec="recency decay, half-life 8y (sensitivity)"),
    "xgb_A_seed11": dict(feats="A",   seed=11, role="component", spec="xgb_A seed 11 (component of xgb_A_3seed)"),
    "xgb_A_seed23": dict(feats="A",   seed=23, role="component", spec="xgb_A seed 23 (component of xgb_A_3seed)"),
}
DERIVED = {
    "xgb_A_3seed": dict(op="mean_raw",   members=["xgb_A", "xgb_A_seed11", "xgb_A_seed23"], role="challenger",
                        spec="mean of raw xgb_A OOS preds at seeds 7/11/23"),
    "ens_A_AEF":   dict(op="mean_rank",  members=["xgb_A", "xgb_AEF"], role="challenger",
                        spec="mean within-date pct-rank of the saved v1 preds"),
    "ens_5":       dict(op="mean_rank",  members=["xgb_A", "xgb_AEF", "ridge_AEF", "xgb_AEF_y42", "xgb_AEF_y10"],
                        role="challenger", spec="mean within-date pct-rank of the saved v1 preds (list fixed in SPEC)"),
    "xgb_A_mom":   dict(op="rank_blend", members=["xgb_A"], role="challenger",
                        spec="0.5*rank(xgb_A pred) + 0.5*rank(r_12_1) within date"),
}
INCUMBENT = "xgb_A"
CHALLENGERS = [k for k, v in list(RETRAIN.items()) + list(DERIVED.items()) if v["role"] == "challenger"]
ALL_CONFIGS = [INCUMBENT] + list(RETRAIN) + list(DERIVED)

def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

# ----------------------------------------------------------------------------- data
_CACHE = {}
def load_cols(cols):
    """W.load semantics (rows in (fdate, symbol) order, RangeIndex, fyear) but only the columns we need, and with the
    arrow buffers released during conversion (self_destruct) so the read peak stays inside the memory budget.
    The dataset is written in (fdate, symbol) order; the sort is applied only if that is ever not true."""
    import pyarrow.parquet as pq
    key = tuple(sorted(set(cols)))
    if key not in _CACHE:
        t = pq.read_table(DS_PATH, columns=list(key))
        d = t.to_pandas(self_destruct=True, split_blocks=True); del t; gc.collect()
        if not d.fdate.is_monotonic_increasing:
            d = d.sort_values(["fdate", "symbol"])
        d = d.reset_index(drop=True); d["fyear"] = d.fdate.dt.year.astype("int16"); _CACHE[key] = d
    return _CACHE[key]

def feature_list(which):
    meta_a = json.load(open(os.path.join(ROOT, "results", "dataset_a_meta.json")))
    import pyarrow.parquet as pq
    cols = set(pq.ParquetFile(DS_PATH).schema_arrow.names)
    A = [f for f in meta_a["features"] if f in cols and f not in ("dv20_med", "hist_days", "n_names")]
    if which == "A": return A
    ef = json.load(open(os.path.join(ROOT, "results", "dataset_meta.json")))["blocks"]["EF"]
    EF = [f for f in ef if f in cols and f != "mcap_pit"]
    return A + EF

def rank_chunked(feats, chunk=8):
    """W.rank_transform is column-wise independent, so rank a few feature columns at a time, reading each chunk straight
    from the parquet, into a preallocated float32 array. The full feature block is never resident: peak stays ~2 GB
    (this Mac has 16 GB and another lane is building datasets). Numerically identical to one W.rank_transform call."""
    base = pd.read_parquet(DS_PATH, columns=["fdate"])          # file is written in (fdate, symbol) order
    Xa = np.empty((len(base), len(feats)), dtype="float32")
    for i in range(0, len(feats), chunk):
        cs = feats[i:i + chunk]
        part = pd.read_parquet(DS_PATH, columns=cs)
        assert len(part) == len(base)
        part.insert(0, "fdate", base.fdate.values)
        r = W.rank_transform(part, cs)
        Xa[:, i:i + len(cs)] = r.values
        del part, r; gc.collect()
    del base; gc.collect()
    return Xa

# ----------------------------------------------------------------------------- training (retrains)
def run_train(name, cfg):
    feats = feature_list(cfg["feats"])
    keep = load_cols(["fdate", "symbol", LAB, "daily", "matured_21"])        # training needs nothing else
    keep = keep.copy(); keep["symbol"] = keep.symbol.astype("category")
    _CACHE.clear(); gc.collect()
    log(f"{name}: {len(keep):,} rows, {len(feats)} feats, ranking ...")
    Xa = rank_chunked(feats)
    assert len(Xa) == len(keep)
    # spill the rank matrix to disk and memory-map it: it is read-only from here on, so it becomes evictable
    # file-backed pages instead of ~1 GB of anonymous RSS (this Mac has 16 GB and another lane is building data).
    xpath = os.path.join(SCRATCH, f"X_{name}.npy"); np.save(xpath, Xa)
    nb = Xa.nbytes; del Xa; gc.collect()
    X = np.load(xpath, mmap_mode="r")
    log(f"{name}: ranked, X {nb / 2**30:.2f} GB memmapped at {xpath}")
    buf = np.empty((int(((keep.matured_21 == 1) & (keep.daily == 0)).sum()) + 1, len(feats)), dtype="float32")
    from xgboost import XGBRegressor
    mat = (keep.matured_21 == 1) & keep[LAB].notna()
    preds = pd.Series(np.nan, index=keep.index, dtype="float64")
    hl = cfg.get("hl"); seed = cfg.get("seed", W.SEED)
    folds = {}
    def fold(test, cutoff, tag):
        tr = mat & (keep.fdate <= cutoff) & (keep.daily == 0); itr = np.where(tr)[0]
        ite = np.where(test & keep[LAB].notna())[0]
        if len(ite) == 0: return
        t1 = time.time()
        ytr = np.clip(keep[LAB].values[itr], -0.5, 0.5)
        sw = None
        if hl:
            age = (np.datetime64(pd.Timestamp(cutoff)) - keep.fdate.values[itr]) / np.timedelta64(1, "D") / 365.25
            sw = np.power(0.5, np.clip(age, 0, None) / hl).astype("float64")
        m = XGBRegressor(n_estimators=500, max_depth=4, learning_rate=0.03, subsample=0.8, colsample_bytree=0.6,
                         min_child_weight=200, reg_lambda=5.0, tree_method="hist", n_jobs=6, random_state=seed,
                         objective="reg:pseudohubererror")
        np.take(X, itr, axis=0, out=buf[:len(itr)])
        m.fit(buf[:len(itr)], ytr, sample_weight=sw)
        preds.iloc[ite] = m.predict(np.asarray(X[ite]))
        folds[tag] = {"n_train": int(len(itr)), "n_test": int(len(ite)), "cutoff": str(pd.Timestamp(cutoff).date()),
                      "secs": round(time.time() - t1, 1), "w_mean": float(sw.mean()) if sw is not None else 1.0}
        log(f"  {name} {tag}: train {len(itr):,} test {len(ite):,} w_mean {folds[tag]['w_mean']:.3f} ({folds[tag]['secs']}s)")
        del m; gc.collect()
    for Y in OOS_YEARS:
        fold((keep.fyear == Y) & (keep.daily == 0) & (keep.fdate < ACCEPT_FROM),
             pd.Timestamp(f"{Y}-01-01") - pd.Timedelta(days=PURGE_DAYS), str(Y))
    fold(keep.fdate >= ACCEPT_FROM, pd.Timestamp(ACCEPT_FROM) - pd.Timedelta(days=PURGE_DAYS), "accept")
    k = preds.notna()
    pd.DataFrame({"fdate": keep.fdate[k], "symbol": keep.symbol[k], "pred": preds[k].astype("float32")}) \
      .to_parquet(os.path.join(PRED_DIR, f"{name}.parquet"), index=False)
    log(f"{name}: saved {int(k.sum()):,} preds")
    json.dump({"config": name, "feats": cfg["feats"], "n_feats": len(feats), "hl": hl, "seed": seed, "folds": folds,
               "ts": time.strftime("%Y-%m-%d %H:%M")},
              open(os.path.join(ROOT, "results", f"wf2_train_{name}.json"), "w"), indent=1)
    del X, buf, keep, preds; gc.collect()
    try: os.remove(xpath)
    except OSError: pass

# ----------------------------------------------------------------------------- derived predictions
def _pred(name):
    p = os.path.join(PRED_DIR, f"{name}.parquet")
    return pd.read_parquet(p) if os.path.exists(p) else None

def build_derived(name, cfg, ev):
    ms = [_pred(m) for m in cfg["members"]]
    if any(m is None for m in ms): return None
    if cfg["op"] == "rank_blend":
        p = ms[0].merge(ev[["fdate", "symbol", "r_12_1"]], on=["fdate", "symbol"], how="inner")
        g = p.groupby("fdate")
        p["pred"] = 0.5 * g.pred.rank(pct=True) + 0.5 * g.r_12_1.rank(pct=True)
        return p[["fdate", "symbol", "pred"]].dropna()
    base = ms[0].rename(columns={"pred": "p0"})
    for i, m in enumerate(ms[1:], 1):
        base = base.merge(m.rename(columns={"pred": f"p{i}"}), on=["fdate", "symbol"], how="inner")
    cols = [f"p{i}" for i in range(len(ms))]
    if cfg["op"] == "mean_rank":
        g = base.groupby("fdate")
        base["pred"] = np.mean([g[c].rank(pct=True).values for c in cols], axis=0)
    else:                                                # mean_raw
        base["pred"] = base[cols].mean(axis=1)
    return base[["fdate", "symbol", "pred"]].dropna()

# ----------------------------------------------------------------------------- evaluation
def pick(df, col, k, one_per_sector=True):
    d = df.sort_values(["fdate", col], ascending=[True, False])
    if one_per_sector: d = d.groupby("fdate", group_keys=False).apply(lambda g: g.drop_duplicates("sector").head(k))
    else: d = d.groupby("fdate", group_keys=False).head(k)
    return d

def rule_rows(f, rule):
    """f = floored rows ($10M/day) of one era with pred, y, raw, spy, atr_pct14, beta_63, sector, mae, log_dv20."""
    if rule == "top10_ra_sector":    return pick(f, "ra", 10)
    if rule == "top5_ra_sector":     return pick(f, "ra", 5)
    if rule == "top10_ra_floor100":  return pick(f[f.log_dv20 >= FLOOR100], "ra", 10)
    if rule == "top10_ra_margin":
        g = f[(f.pred > 0) & (f.groupby("fdate").pred.rank(pct=True) >= 0.8)]
        return pick(g, "ra", 10)
    if rule == "top10_rankblend":
        g = f.assign(blend=f.groupby("fdate").pred.rank(pct=True) - 0.5 * f.groupby("fdate").atr_pct14.rank(pct=True))
        return pick(g, "blend", 10)
    raise ValueError(rule)

def mdd(rets, nslot=NSLOT):
    """Overlapping 21-session tranches -> nslot staggered compounded curves, averaged. Same construction for SPY."""
    r = np.asarray(rets, "float64"); r = r[~np.isnan(r)]     # spy_ret_21 is missing on the first 25 formation dates
    if len(r) < nslot * 3: return None
    n = min(len(r[s::nslot]) for s in range(nslot))
    curves = np.vstack([np.cumprod(1.0 + r[s::nslot][:n]) for s in range(nslot)])
    v = curves.mean(axis=0); peak = np.maximum.accumulate(v)
    return float((v / peak - 1.0).min() * 100)

def per_date(top):
    beta = top.beta_63.clip(0, 3).fillna(1)
    t = top.assign(vs=top.raw - top.spy, vsb=top.raw - beta * top.spy,
                   stopped=np.where(top.mae <= -3 * top.atr_pct14, -3 * top.atr_pct14, top.raw))
    return t.groupby("fdate").agg(ex=("y", "mean"), med=("y", "median"), raw=("raw", "mean"), spy=("spy", "first"),
                                  vs=("vs", "mean"), vsb=("vsb", "mean"), st=("stopped", "mean"),
                                  atr=("atr_pct14", "median"), n=("y", "size"))

def rule_metrics(f, rule):
    top = rule_rows(f, rule); pdm = per_date(top); ann = 252.0 / H
    net = pdm.raw - COST; spyt = pdm.spy
    hedge = spyt + pdm.vsb - COST - HEDGE_COST          # SPEC §4.1 hedged expression
    hx = hedge - spyt                                   # hedged book minus SPY buy-and-hold, per tranche
    yrs_vs = pdm.groupby(pdm.index.year).vs.mean(); yrs_h = hx.groupby(hx.index.year).mean()
    m = {"dates": int(len(pdm)), "n_per_date": float(pdm.n.mean()),
         "excess_mean_pct": float(pdm.ex.mean() * 100), "excess_ci_pct": [x * 100 for x in W.boot(pdm.ex)],
         "excess_median_pct": float(pdm.med.median() * 100), "share_neg": float((top.y < 0).mean()),
         "p05_pct": float(top.y.quantile(0.05) * 100), "median_atr_pct": float(pdm.atr.median() * 100),
         "vs_spy_pct": float(pdm.vs.mean() * 100), "vs_spy_ci_pct": [x * 100 for x in W.boot(pdm.vs)],
         "vs_spy_beta_adj_pct": float(pdm.vsb.mean() * 100), "vs_spy_beta_adj_ci_pct": [x * 100 for x in W.boot(pdm.vsb)],
         "years_vs_spy_pos": int((yrs_vs > 0).sum()), "n_years": int(len(yrs_vs)),
         "book_ann_net_pct": float(net.mean() * ann * 100), "spy_ann_pct": float(spyt.mean() * ann * 100),
         "book_sharpe_tranche": float(net.mean() / net.std() * np.sqrt(ann)) if net.std() > 0 else None,
         "spy_sharpe_tranche": float(spyt.mean() / spyt.std() * np.sqrt(ann)) if spyt.std() > 0 else None,
         "book_maxdd_pct": mdd(net.values), "spy_maxdd_pct": mdd(spyt.values),
         "stop3atr_mean_pct": float(pdm.st.mean() * 100),
         "hedge_mean_tranche_pct": float(hedge.mean() * 100), "hedge_ann_pct": float(hedge.mean() * ann * 100),
         "hedge_sharpe_tranche": float(hedge.mean() / hedge.std() * np.sqrt(ann)) if hedge.std() > 0 else None,
         "hedge_maxdd_pct": mdd(hedge.values),
         "hedge_minus_spy_pct": float(hx.mean() * 100), "hedge_minus_spy_ci_pct": [x * 100 for x in W.boot(hx)],
         "hedge_years_pos": int((yrs_h > 0).sum()), "hedge_dates": int(hx.notna().sum())}
    return m, pdm, hx, top

def ic_series(f):
    return f.groupby("fdate")[["pred", "y"]].apply(
        lambda g: spearmanr(g.pred, g.y).correlation if len(g) > 30 else np.nan).dropna()

def turnover(f_daily, rule):
    if len(f_daily) == 0: return None
    top = rule_rows(f_daily, rule)
    lists = top.groupby("fdate").symbol.apply(set).sort_index()
    if len(lists) < 3: return None
    ov = []
    for a, b in zip(lists.values[:-1], lists.values[1:]):
        k = min(len(a), len(b))
        if k: ov.append(len(a & b) / k)
    return {"dates": int(len(lists)), "overlap_pct": float(np.mean(ov) * 100), "turnover_pct": float(100 - np.mean(ov) * 100)}

def evaluate_config(name, preds, ev, emax):
    p = ev.merge(preds, on=["fdate", "symbol"], how="inner")
    p = p[p.fdate <= emax]
    out = {}; series = {}
    for era, sub in (("pooled", p[(p.fdate < ACCEPT_FROM) & (p.daily == 0)]),
                     ("accept", p[p.fdate >= ACCEPT_FROM])):
        f = sub[sub.y.notna() & (sub.log_dv20 >= FLOOR)].copy()
        if len(f) == 0: continue
        f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
        sc = W.screening(f); ics = ic_series(f)
        yic = ics.groupby(ics.index.year).mean()
        sc["ic_years_pos"] = int((yic > 0).sum()); sc["ic_n_years"] = int(len(yic))
        sc["ic_by_year"] = {str(k): round(float(v), 4) for k, v in yic.items()}
        e = {"screen": sc, "rules": {}}
        ser = {"ic": ics, "rules": {}}
        for r in RULES:
            m, pdm, hx, _ = rule_metrics(f, r)
            e["rules"][r] = m; ser["rules"][r] = {"ex": pdm.ex, "vs": pdm.vs, "vsb": pdm.vsb, "hx": hx}
        out[era] = e; series[era] = ser
    fd = p[(p.fdate >= ACCEPT_FROM) & (p.daily == 1)]
    fd = fd[fd.y.notna() & (fd.log_dv20 >= FLOOR)].copy()
    if len(fd):
        fd["ra"] = fd.pred / fd.atr_pct14.clip(lower=0.01)
        out["turnover"] = {r: turnover(fd, r) for r in RULES}
        out["turnover"]["daily_dates"] = int(fd.fdate.nunique())
    out["n_rows_pooled"] = int(((p.fdate < ACCEPT_FROM) & (p.daily == 0)).sum())
    return out, series

def paired(a, b):
    """Paired month-block bootstrap CI of (a - b) on common dates."""
    a, b = a.dropna(), b.dropna(); idx = a.index.intersection(b.index)
    if len(idx) < 10: return None
    d = (a.loc[idx] - b.loc[idx])
    return {"mean": float(d.mean()), "ci": W.boot(d), "n_dates": int(len(idx))}

# ----------------------------------------------------------------------------- reproduction check
def repro_check(cfgres):
    v1 = json.load(open(V1_JSON))["xgb_A"]["pooled"]
    got = cfgres["pooled"]
    chk = {"v1_ic": v1["screen"]["ic_mean"], "v2_ic": got["screen"]["ic_mean"],
           "v1_ra_top10_excess_pct": v1["sel"][PROD]["excess_mean_pct"], "v2_ra_top10_excess_pct": got["rules"][PROD]["excess_mean_pct"],
           "v1_ra_top10_vs_spy_pct": v1["sel"][PROD]["vs_spy_pct"], "v2_ra_top10_vs_spy_pct": got["rules"][PROD]["vs_spy_pct"],
           "v1_dates": v1["screen"]["dates"], "v2_dates": got["screen"]["dates"],
           "v1_top5_excess_pct": v1["sel"]["top5_ra_sector"]["excess_mean_pct"], "v2_top5_excess_pct": got["rules"]["top5_ra_sector"]["excess_mean_pct"]}
    chk["max_abs_diff"] = max(abs(chk["v1_ic"] - chk["v2_ic"]), abs(chk["v1_ra_top10_excess_pct"] - chk["v2_ra_top10_excess_pct"]),
                              abs(chk["v1_ra_top10_vs_spy_pct"] - chk["v2_ra_top10_vs_spy_pct"]),
                              abs(chk["v1_top5_excess_pct"] - chk["v2_top5_excess_pct"]))
    chk["dates_match"] = bool(chk["v1_dates"] == chk["v2_dates"])
    chk["pass"] = bool(chk["max_abs_diff"] < 1e-6 and chk["dates_match"])
    return chk

# ----------------------------------------------------------------------------- decisions
def decisions(res, series):
    inc = res["configs"][INCUMBENT]
    out = {"champion_swap": {}, "rule_swap": {}, "S3h": {}}
    qual = []
    for c in CHALLENGERS:
        if c not in res["configs"]: continue
        pv = res["configs"][c].get("paired_vs_incumbent", {})
        ic = pv.get("ic"); ex = pv.get(f"excess_{PROD}")
        ok = bool(ic and ex and ic["ci"][0] > 0 and ex["ci"][0] > 0)
        out["champion_swap"][c] = {"ic_diff": ic, "excess_diff": ex, "both_ci_above_zero": ok}
        if ok: qual.append(c)
    out["champion_swap"]["_qualifying"] = qual
    out["champion_swap"]["_decision"] = ("NO SWAP - xgb_A stays champion" if not qual else
                                         f"SWAP to {max(qual, key=lambda c: res['configs'][c]['paired_vs_incumbent']['ic']['ci'][0])}")
    champ = INCUMBENT if not qual else max(qual, key=lambda c: res["configs"][c]["paired_vs_incumbent"]["ic"]["ci"][0])
    out["champion_swap"]["_champion"] = champ
    s = series[champ]["pooled"]["rules"]; base = s[PROD]["ex"]
    tv = res["configs"][champ].get("turnover", {})
    t0 = (tv.get(PROD) or {}).get("turnover_pct")
    for r in RULES:
        if r == PROD: continue
        d = paired(s[r]["ex"], base); t = (tv.get(r) or {}).get("turnover_pct")
        not_lower = bool(d and d["ci"][1] > 0)
        cut = bool(t is not None and t0 is not None and (t0 - t) >= 10.0)
        out["rule_swap"][r] = {"excess_diff_vs_production": d, "turnover_pct": t, "production_turnover_pct": t0,
                               "turnover_drop_points": (None if t is None or t0 is None else float(t0 - t)),
                               "excess_not_lower": not_lower, "turnover_lower_by_10": cut, "swap": bool(not_lower and cut)}
    win = [r for r, v in out["rule_swap"].items() if v["swap"]]
    out["rule_swap"]["_decision"] = ("NO SWAP - top10_ra_sector stays the production rule" if not win else f"SWAP to {win[0]}")
    h = res["configs"][champ]["pooled"]["rules"][PROD]
    out["S3h"] = {"champion": champ, "rule": PROD, "hedge_minus_spy_pct": h["hedge_minus_spy_pct"],
                  "hedge_minus_spy_ci_pct": h["hedge_minus_spy_ci_pct"], "years_pos": h["hedge_years_pos"],
                  "n_years": h["n_years"], "hedge_ann_pct": h["hedge_ann_pct"], "spy_ann_pct": h["spy_ann_pct"],
                  "hedge_sharpe_tranche": h["hedge_sharpe_tranche"], "spy_sharpe_tranche": h["spy_sharpe_tranche"],
                  "hedge_maxdd_pct": h["hedge_maxdd_pct"], "spy_maxdd_pct": h["spy_maxdd_pct"],
                  "pass": bool(h["hedge_minus_spy_ci_pct"][0] > 0 and h["hedge_years_pos"] >= 6)}
    return out

# ----------------------------------------------------------------------------- main
def cmd_eval():
    ev = load_cols(EVAL_COLS).rename(columns={LAB: "y", RAWC: "raw", SPYC: "spy", "mae_21": "mae"})
    inc = _pred(INCUMBENT); emax = inc.fdate.max()
    log(f"eval: incumbent preds through {emax.date()} (common evaluation cap)")
    res = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "spec": "SPEC.md §4.1 (pre-registered 2026-09-17 05:15 SGT)",
                    "incumbent": INCUMBENT, "challengers": CHALLENGERS, "rules": RULES, "production_rule": PROD,
                    "eval_max_fdate": str(emax.date()), "dataset": os.path.basename(DS_PATH), "label": LAB, "H": H,
                    "floor": "log_dv20 >= ln(1e7); floor100 rule uses ln(1e8)", "cost_pct": COST * 100,
                    "hedge_cost_pct": HEDGE_COST * 100, "boot": "month-block, 400 draws, W.boot (seed 7)",
                    "mdd_construction": f"{NSLOT} staggered compounded tranche curves averaged; identical for SPY"},
           "configs": {}}
    series = {}
    for name in ALL_CONFIGS:
        if name in DERIVED:
            p = build_derived(name, DERIVED[name], ev)
            if p is None: log(f"skip {name} (members missing)"); continue
            p.to_parquet(os.path.join(PRED_DIR, f"{name}.parquet"), index=False)
        else:
            p = _pred(name)
            if p is None: log(f"skip {name} (no preds)"); continue
        r, s = evaluate_config(name, p, ev, emax)
        meta = RETRAIN.get(name) or DERIVED.get(name) or {"role": "incumbent", "spec": "v1 champion (saved preds)"}
        r["role"] = meta["role"]; r["spec"] = meta["spec"]
        r["source"] = "saved_v1" if name == INCUMBENT else ("retrain" if name in RETRAIN else "derived")
        res["configs"][name] = r; series[name] = s
        log(f"{name}: pooled IC {r['pooled']['screen']['ic_mean']:+.4f} | {PROD} excess {r['pooled']['rules'][PROD]['excess_mean_pct']:+.2f}%")
    res["repro_check"] = repro_check(res["configs"][INCUMBENT])
    log(f"repro check: {res['repro_check']}")
    for name in res["configs"]:
        if name == INCUMBENT: continue
        pv = {"ic": paired(series[name]["pooled"]["ic"], series[INCUMBENT]["pooled"]["ic"])}
        for r in RULES:
            pv[f"excess_{r}"] = paired(series[name]["pooled"]["rules"][r]["ex"], series[INCUMBENT]["pooled"]["rules"][r]["ex"])
            pv[f"hedge_{r}"] = paired(series[name]["pooled"]["rules"][r]["hx"], series[INCUMBENT]["pooled"]["rules"][r]["hx"])
        res["configs"][name]["paired_vs_incumbent"] = pv
    res["decisions"] = decisions(res, series)
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")
    log(f"champion: {res['decisions']['champion_swap']['_decision']}")
    log(f"rule    : {res['decisions']['rule_swap']['_decision']}")
    log(f"S3h     : pass={res['decisions']['S3h']['pass']}")

def main():
    a = sys.argv[1:] or ["eval"]
    if a[0] == "repro":
        ev = load_cols(EVAL_COLS).rename(columns={LAB: "y", RAWC: "raw", SPYC: "spy", "mae_21": "mae"})
        p = _pred(INCUMBENT); r, _ = evaluate_config(INCUMBENT, p, ev, p.fdate.max())
        print(json.dumps(repro_check(r), indent=1))
    elif a[0] == "train":
        for n in a[1:]:
            if os.path.exists(os.path.join(PRED_DIR, f"{n}.parquet")) and not os.environ.get("FORCE"):
                log(f"skip {n} (preds exist)"); continue
            log(f"=== train {n} ==="); run_train(n, RETRAIN[n])
    else: cmd_eval()

if __name__ == "__main__": main()
