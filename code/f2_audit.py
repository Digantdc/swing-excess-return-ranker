#!/usr/bin/env python3
"""LANE F2 stage 2: the feature audit itself -> results/feature_audit_m022.json.

Sections: 1 univariate IC (y21/y10/y42, pooled + floored), 2 EF coverage & informative
missingness, 3 correlation clusters + VIF, 4 ATR and size controls, 5 segmentation of a
pooled linear score, 6 level/rank drift (PSI), 7 the core-set recommendation.
"""
import json, os, sys, time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from f2_lib import CACHE, load_cache, date_ic, block_ci, psi, within_date_rank, tercile_mask, _rank_block

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
t0 = time.time(); log = lambda m: print(f"[{time.time()-t0:6.0f}s] {m}", flush=True)
FLOOR = np.log(1e7)
NDRAW = 300
STAGES = set(sys.argv[1:]) or {"1", "2", "3", "4", "5", "6", "7"}

meta, X, aux = load_cache()
feats = meta["feats"]; EF = set(meta["EF"]); A = set(meta["A"])
fi = {f: i for i, f in enumerate(feats)}
starts = aux["starts"].astype("int64")
dates = aux["dates"].astype("datetime64[D]")
year = aux["year"]; ym = aux["ym"]
y21 = aux["y21"]; y10 = aux.get("y10"); y42 = aux.get("y42")
sec_codes = aux["sector_codes"]; sec_names = list(aux["sector_names"])
n, p = X.shape
date_year = year[starts[:-1]]
date_ym = ym[starts[:-1]]
log(f"cache {n:,} x {p} | {len(starts)-1} dates {dates[0]}..{dates[-1]}")

floor_rows = np.asarray(X[:, fi["log_dv20"]]) >= FLOOR
log(f"floored rows {floor_rows.mean():.3f} ({floor_rows.sum():,})")
FDICT = json.load(open(os.path.join(ROOT, "results", "feature_dictionary.json")))
OUT = {"lane": "F2", "built": time.strftime("%Y-%m-%d %H:%M"), "dataset": meta["dataset"],
       "rows": int(n), "n_features": int(p), "n_dates": int(len(starts) - 1),
       "span": [str(dates[0]), str(dates[-1])], "floor": "log_dv20 >= ln(1e7)",
       "floored_row_share": float(floor_rows.mean()),
       "n_A": len(A), "n_EF": len(EF)}
RESJ = os.path.join(ROOT, "results", "feature_audit_m022.json")
if os.path.exists(RESJ):
    try:
        prev = json.load(open(RESJ)); prev.update(OUT); OUT = prev
    except Exception as e:
        log(f"  (could not merge previous json: {e})")
CJ = os.path.join(CACHE, "ic.npz")


def summarize(ic, tag):
    with np.errstate(invalid="ignore"):
        mean = np.nanmean(ic, 0)
        sd = np.nanstd(ic, 0)
    nd = np.isfinite(ic).sum(0)
    icir = np.where(sd > 0, mean / sd, np.nan)
    t = icir * np.sqrt(np.maximum(nd, 1))
    yrs = np.arange(2005, 2026)
    ypos = np.zeros(ic.shape[1]); ycnt = np.zeros(ic.shape[1])
    for yy in yrs:
        m = date_year == yy
        if not m.any():
            continue
        with np.errstate(invalid="ignore"):
            v = np.nanmean(ic[m], 0)
        ycnt += np.isfinite(v); ypos += np.nan_to_num(v > 0) * np.isfinite(v)
    return {"tag": tag, "mean": mean, "icir": icir, "t": t, "ndates": nd,
            "yr_pos": ypos, "yr_cnt": ycnt}


# ------------------------------------------------------------------ 1 univariate IC
if "1" in STAGES or not os.path.exists(CJ):
    ICS = {}
    for lab, yv, rows, tag in [("y21", y21, None, "y21_pooled"), ("y21", y21, floor_rows, "y21_floored"),
                               ("y10", y10, floor_rows, "y10_floored"), ("y42", y42, floor_rows, "y42_floored"),
                               ("y10", y10, None, "y10_pooled"), ("y42", y42, None, "y42_pooled")]:
        if yv is None:
            continue
        ic, nob = date_ic(X, yv, starts, rows=rows)
        ICS[tag] = ic
        log(f"  IC {tag}: dates {np.isfinite(ic).sum(0).max()} meanIC(range) {np.nanmean(ic,0).min():+.4f}..{np.nanmean(ic,0).max():+.4f}")
    np.savez_compressed(CJ, **ICS)
ICS = dict(np.load(CJ))
S = {k: summarize(v, k) for k, v in ICS.items()}

if "1" in STAGES:
    lo_p, hi_p = block_ci(ICS["y21_pooled"], date_ym, NDRAW)
    lo_f, hi_f = block_ci(ICS["y21_floored"], date_ym, NDRAW)
    rows = []
    for j, f in enumerate(feats):
        d = FDICT.get(f, {})
        exp = str(d.get("expected_sign", "?")).strip()
        exps = exp[0] if exp[:1] in "+-" else "?"
        mf = S["y21_floored"]["mean"][j]
        rows.append({
            "feature": f, "block": "A" if f in A else "EF",
            "ic_pooled": float(S["y21_pooled"]["mean"][j]), "ic": float(mf),
            "ci_lo": float(lo_f[j]), "ci_hi": float(hi_f[j]),
            "ci_lo_pooled": float(lo_p[j]), "ci_hi_pooled": float(hi_p[j]),
            "icir": float(S["y21_floored"]["icir"][j]), "t": float(S["y21_floored"]["t"][j]),
            "ndates": int(S["y21_floored"]["ndates"][j]),
            "yrs_pos": f"{int(S['y21_floored']['yr_pos'][j])}/{int(S['y21_floored']['yr_cnt'][j])}",
            "ic_y10": float(S["y10_floored"]["mean"][j]) if "y10_floored" in S else None,
            "ic_y42": float(S["y42_floored"]["mean"][j]) if "y42_floored" in S else None,
            "expected_sign": exps, "definition": d.get("definition", ""),
            "sign_conflict": bool(exps in "+-" and np.isfinite(mf) and abs(S["y21_floored"]["t"][j]) > 2
                                  and np.sign(mf) != (1 if exps == "+" else -1)),
        })
    for r in rows:
        h = [r["ic_y10"], r["ic"], r["ic_y42"]]
        if all(v is not None and np.isfinite(v) for v in h):
            r["horizon_profile"] = "rising" if h[2] > h[1] > h[0] else ("falling" if h[2] < h[1] < h[0] else "hump/mixed")
            r["h_ratio_42_10"] = float(h[2] / h[0]) if abs(h[0]) > 1e-4 else None
    OUT["univariate"] = sorted(rows, key=lambda r: -abs(r["ic"]) if np.isfinite(r["ic"]) else 0)
    OUT["sign_conflicts"] = [r["feature"] for r in rows if r["sign_conflict"]]
    log(f"  stage1 done; {len(OUT['sign_conflicts'])} sign conflicts")

# ------------------------------------------------------------------ 2 EF coverage + informative missingness
if "2" in STAGES:
    yrs = list(range(2003, 2026))
    cov = {}
    EFl = [f for f in feats if f in EF]
    for f in EFl:
        col = np.asarray(X[:, fi[f]])
        ok = np.isfinite(col)
        cov[f] = {str(yy): round(float(ok[year == yy].mean()), 3) for yy in yrs if (year == yy).any()}
    # informative missingness: per date, mean within-date pct-rank of y21 for missing vs covered
    yrank = np.empty(n, "float32")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        v = y21[a:b].astype("float64")
        yrank[a:b] = (_rank_block(v[:, None])[:, 0] / (len(v) + 1)).astype("float32")
    miss = {}
    for f in EFl:
        col = np.asarray(X[:, fi[f]]); ok = np.isfinite(col)
        diffs = []
        for d in range(len(starts) - 1):
            a, b = starts[d], starts[d + 1]
            o = ok[a:b]
            if o.all() or (~o).all() or o.sum() < 30 or (~o).sum() < 30:
                continue
            yr_ = yrank[a:b]
            with np.errstate(invalid="ignore"):
                diffs.append(float(np.nanmean(yr_[~o]) - np.nanmean(yr_[o])))
        dd = np.array(diffs); dd = dd[np.isfinite(dd)]
        if len(dd) > 30:
            miss[f] = {"n_dates": int(len(dd)), "mean_rank_gap_missing_minus_covered": round(float(dd.mean()), 4),
                       "t": round(float(dd.mean() / (dd.std(ddof=1) / np.sqrt(len(dd)))), 2),
                       "cover_all": round(float(ok.mean()), 3)}
    # binary EF flags are never 'missing'; what ramps is their mean, so report that too
    flagm = {}
    for f in EFl:
        col = np.asarray(X[:, fi[f]])
        u = np.unique(col[np.isfinite(col)][:200000])
        if len(u) <= 2 and set(np.round(u, 6)) <= {0.0, 1.0}:
            flagm[f] = {str(yy): round(float(np.nanmean(col[year == yy])), 3) for yy in yrs if (year == yy).any()}
    OUT["ef_flag_mean_by_year"] = flagm
    # first year each EF feature clears 10% coverage (the availability ramp)
    OUT["ef_first_year_cov10"] = {f: next((y for y in sorted(cov[f]) if cov[f][y] >= 0.10), None) for f in EFl}
    OUT["ef_coverage_by_year"] = cov
    OUT["ef_informative_missingness"] = miss
    OUT["ef_low_coverage"] = sorted([f for f in EFl if np.isfinite(np.asarray(X[:, fi[f]])).mean() < 0.30])
    log(f"  stage2 done; low-coverage EF {len(OUT['ef_low_coverage'])}")

# ------------------------------------------------------------------ 3 correlation clusters + VIF
if "3" in STAGES:
    rpd = n / (len(starts) - 1)
    dsel = np.arange(0, len(starts) - 1, max(1, int(np.ceil((len(starts) - 1) / max(1.0, 400_000 / rpd)))))
    nrow = int(sum(starts[d + 1] - starts[d] for d in dsel))
    log(f"  corr sample {nrow:,} rows from {len(dsel)}/{len(starts)-1} dates")
    R = np.empty((nrow, p), "float32"); pos = 0
    for d in dsel:
        a, b = starts[d], starts[d + 1]
        Xb = np.asarray(X[a:b]).astype("float64")
        r = _rank_block(Xb); cnt = np.isfinite(Xb).sum(0).astype("float64")
        with np.errstate(invalid="ignore", divide="ignore"):
            R[pos:pos + (b - a)] = (r / np.where(cnt > 0, cnt + 1, np.nan)).astype("float32")
        pos += b - a
    M = np.isfinite(R).astype("float32"); Z = np.where(np.isfinite(R), R, 0).astype("float32")
    nij = M.T @ M
    sx = Z.T @ M; sxx = (Z * Z).T @ M; sxy = Z.T @ Z
    with np.errstate(invalid="ignore", divide="ignore"):
        num = nij * sxy - sx * sx.T
        den = np.sqrt(np.maximum(nij * sxx - sx * sx, 0) * np.maximum(nij * sxx.T - sx.T * sx.T, 0))
        C = np.where((den > 0) & (nij > 500), num / den, np.nan)
    np.fill_diagonal(C, 1.0)
    np.save(os.path.join(CACHE, "corr.npy"), C)
    absC = np.abs(np.nan_to_num(C)); np.fill_diagonal(absC, 0)
    adj = absC >= 0.8
    lab = -np.ones(p, int); k = 0
    for i in range(p):
        if lab[i] >= 0:
            continue
        stack = [i]; lab[i] = k
        while stack:
            u = stack.pop()
            for v in np.where(adj[u])[0]:
                if lab[v] < 0:
                    lab[v] = k; stack.append(v)
        k += 1
    icf = S["y21_floored"]["mean"]; tf = np.abs(S["y21_floored"]["t"])
    PRIOR = {  # economic preference inside a cluster: canonical / lowest-lag / most interpretable
        "r_21d": 3, "r_12_1": 3, "resid_mom_6_1": 3, "atr_pct14": 3, "log_dv20": 3, "rng52w_pos": 3,
        "log_mcap_pit": 3, "px_52wh": 2, "ear": 2, "sue": 2, "earn_yield": 2, "bm_pit": 2,
        "beta_63": 2, "idio_vol_63": 2, "amihud_21": 1, "mom_score": -1, "accel": -1, "rs_1m": -1,
        "rs_3m": -1, "rs_6m": -1, "rs_1w": -1, "cs_atr_rank": -1, "cs_dv_rank": -1,
    }
    clusters = []
    reps, dropped = [], []
    for c in range(k):
        mem = np.where(lab == c)[0]
        if len(mem) == 1:
            reps.append(int(mem[0])); continue
        score = [(PRIOR.get(feats[j], 0) * 1.0 + (abs(icf[j]) / max(1e-9, np.nanmax(np.abs(icf[mem]))))
                  + 0.3 * (feats[j] in A)) for j in mem]
        rep = int(mem[int(np.argmax(score))])
        reps.append(rep)
        rho = {feats[j]: round(float(C[rep, j]), 3) for j in mem if j != rep}
        clusters.append({"representative": feats[rep], "rep_ic": round(float(icf[rep]), 4),
                         "members": [feats[j] for j in mem],
                         "rho_to_rep": rho,
                         "dropped": [{"feature": feats[j], "rho": rho[feats[j]], "ic": round(float(icf[j]), 4),
                                      "reason": f"|rho|={abs(rho[feats[j]]):.2f} with {feats[rep]}"
                                                + ("; weaker IC" if abs(icf[j]) < abs(icf[rep]) else "; derived/less canonical")}
                                     for j in mem if j != rep]})
        dropped += [feats[j] for j in mem if j != rep]
    reps = sorted(set(reps))
    Cr = C[np.ix_(reps, reps)]
    Cr = np.nan_to_num(Cr, nan=0.0); np.fill_diagonal(Cr, 1.0)
    try:
        inv = np.linalg.inv(Cr + 1e-6 * np.eye(len(reps)))
        vif = np.diag(inv)
    except np.linalg.LinAlgError:
        vif = np.full(len(reps), np.nan)
    OUT["clusters"] = {"threshold": 0.8, "sample_rows": int(pos), "n_clusters_multi": len(clusters),
                       "n_representatives": len(reps), "clusters": clusters,
                       "dropped_features": sorted(dropped),
                       "vif": {feats[j]: round(float(v), 2) for j, v in zip(reps, vif)},
                       "vif_gt_5": [feats[j] for j, v in zip(reps, vif) if np.isfinite(v) and v > 5]}
    json.dump([feats[j] for j in reps], open(os.path.join(CACHE, "reps.json"), "w"))
    log(f"  stage3 done; {len(clusters)} multi-clusters, {len(reps)} reps, {len(dropped)} dropped")

# ------------------------------------------------------------------ 4 ATR and size controls
if "4" in STAGES:
    icf = S["y21_floored"]["mean"]
    top20 = [int(j) for j in np.argsort(-np.abs(np.nan_to_num(icf)))[:20]]
    atr_t = tercile_mask(X, starts, fi["atr_pct14"])
    size_col = "log_mcap_pit" if "log_mcap_pit" in fi else "log_dv20"
    sz_t = tercile_mask(X, starts, fi[size_col])
    ctrl = {}
    for name, tt in [("atr", atr_t), ("size", sz_t)]:
        for t in range(3):
            rows = floor_rows & (tt == t)
            ic, _ = date_ic(X, y21, starts, rows=rows, cols=top20)
            with np.errstate(invalid="ignore"):
                m = np.nanmean(ic, 0); sd = np.nanstd(ic, 0); nd = np.isfinite(ic).sum(0)
            for jj, j in enumerate(top20):
                ctrl.setdefault(feats[j], {})[f"{name}_t{t+1}"] = round(float(m[jj]), 4)
                ctrl[feats[j]][f"{name}_t{t+1}_t"] = round(float(m[jj] / sd[jj] * np.sqrt(max(nd[jj], 1))), 2) if sd[jj] > 0 else None
            log(f"  ctrl {name} t{t+1}: rows/date {rows.sum()/(len(starts)-1):.0f}")
    for f, d in ctrl.items():
        j = fi[f]
        d["ic_all"] = round(float(icf[j]), 4)
        d["survives_atr"] = bool(all(np.sign(d[f"atr_t{t+1}"]) == np.sign(d["ic_all"]) for t in range(3))
                                 and sum(abs(d.get(f"atr_t{t+1}_t") or 0) >= 2 for t in range(3)) >= 2)
        d["survives_size"] = bool(all(np.sign(d[f"size_t{t+1}"]) == np.sign(d["ic_all"]) for t in range(3))
                                  and sum(abs(d.get(f"size_t{t+1}_t") or 0) >= 2 for t in range(3)) >= 2)
        d["survives_both"] = bool(d["survives_atr"] and d["survives_size"])
    OUT["controls"] = {"size_column": size_col, "top20": [feats[j] for j in top20], "detail": ctrl,
                       "survive_both": sorted([f for f, d in ctrl.items() if d["survives_both"]])}
    np.save(os.path.join(CACHE, "atr_t.npy"), atr_t); np.save(os.path.join(CACHE, "sz_t.npy"), sz_t)
    log(f"  stage4 done; {len(OUT['controls']['survive_both'])}/20 survive both")

# ------------------------------------------------------------------ 5 pooled linear score, segmented
if "5" in STAGES:
    reps = json.load(open(os.path.join(CACHE, "reps.json")))
    icf = S["y21_floored"]["mean"]; tf = np.abs(S["y21_floored"]["t"])
    cand = sorted(reps, key=lambda f: -abs(icf[fi[f]]) if np.isfinite(icf[fi[f]]) else 0)
    # top-8 representatives, but require coverage >= 50% so the pooled OLS is estimable
    top8 = []
    for f in cand:
        if np.isfinite(np.asarray(X[:, fi[f]])).mean() >= 0.5:
            top8.append(f)
        if len(top8) == 8:
            break
    cols = [fi[f] for f in top8]
    Rk = within_date_rank(X, starts, cols)
    yrank = np.empty(n, "float32")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        v = y21[a:b].astype("float64")
        yrank[a:b] = (_rank_block(v[:, None])[:, 0] / (len(v) + 1) - 0.5).astype("float32")
    tr = (year >= 2005) & (year <= 2015) & floor_rows & np.isfinite(yrank)
    Rf = np.where(np.isfinite(Rk), Rk, 0.5) - 0.5
    Atr = np.hstack([Rf[tr], np.ones((tr.sum(), 1), "float32")])
    beta, *_ = np.linalg.lstsq(Atr.astype("float64"), yrank[tr].astype("float64"), rcond=None)
    score = (Rf @ beta[:-1]).astype("float32")
    np.save(os.path.join(CACHE, "score.npy"), score)
    te = (year >= 2016) & floor_rows
    Sx = np.where(te, score, np.nan)[:, None]
    seg = {}

    def seg_ic(mask, key):
        ic, _ = date_ic(Sx, y21, starts, rows=mask & te)
        with np.errstate(invalid="ignore"):
            m = float(np.nanmean(ic)); sd = float(np.nanstd(ic)); nd = int(np.isfinite(ic).sum())
        seg[key] = {"ic": round(m, 4), "icir": round(m / sd, 3) if sd > 0 else None, "n_dates": nd,
                    "t": round(m / sd * np.sqrt(max(nd, 1)), 2) if sd > 0 else None,
                    "rows_per_date": round(float((mask & te).sum() / max(nd, 1)), 0)}
    atr_t = np.load(os.path.join(CACHE, "atr_t.npy")); sz_t = np.load(os.path.join(CACHE, "sz_t.npy"))
    seg_ic(np.ones(n, bool), "all_2016_2025")
    for t in range(3):
        seg_ic(atr_t == t, f"atr_t{t+1}")
        seg_ic(sz_t == t, f"size_t{t+1}")
    for c, nm in enumerate(sec_names):
        m = sec_codes == c
        if (m & te).sum() > 20000:
            seg_ic(m, f"sector::{nm}")
    reg = np.asarray(X[:, fi["ew_r_63d"]])
    seg_ic(reg > 0, "regime_ew63_up"); seg_ic(reg <= 0, "regime_ew63_down")
    for f, keys in [("ear_recent", ("ear_recent_1", "ear_recent_0")), ("fund_covered", ("fund_covered_1", "fund_covered_0"))]:
        if f in fi:
            v = np.asarray(X[:, fi[f]])
            seg_ic(v > 0.5, keys[0]); seg_ic(v <= 0.5, keys[1])
    OUT["linear_score"] = {"features": top8, "beta": {f: round(float(b), 4) for f, b in zip(top8, beta[:-1])},
                           "fit_window": "2005-2015 (floored)", "eval_window": "2016-2025 (floored)",
                           "segments": seg}
    log(f"  stage5 done; score IC 2016-25 {seg['all_2016_2025']['ic']:+.4f}")

# ------------------------------------------------------------------ 6 drift (PSI)
if "6" in STAGES:
    per = {"p1": (year >= 2005) & (year <= 2015), "p2": (year >= 2016) & (year <= 2025),
           "p2a": (year >= 2016) & (year <= 2022), "p2b": (year >= 2023)}
    RANK_CACHE = {}
    drift = {}
    lev_all, rk_all = {}, {}
    for f in feats:
        j = fi[f]
        col = np.asarray(X[:, j])
        lev1 = psi(col[per["p1"]], col[per["p2"]])
        lev2 = psi(col[per["p2a"]], col[per["p2b"]])
        drift[f] = {"psi_level_0515_1625": None if lev1 is None or not np.isfinite(lev1) else round(lev1, 3),
                    "psi_level_1622_2326": None if lev2 is None or not np.isfinite(lev2) else round(lev2, 3)}
    # rank PSI: within-date pct ranks (NaN -> its own bin, so coverage shifts still register)
    CH = 25
    for s in range(0, p, CH):
        cols = list(range(s, min(p, s + CH)))
        Rk = within_date_rank(X, starts, cols)
        for jj, j in enumerate(cols):
            f = feats[j]
            r = Rk[:, jj]
            a = psi(r[per["p1"]], r[per["p2"]]); b = psi(r[per["p2a"]], r[per["p2b"]])
            drift[f]["psi_rank_0515_1625"] = None if not np.isfinite(a) else round(float(a), 3)
            drift[f]["psi_rank_1622_2326"] = None if not np.isfinite(b) else round(float(b), 3)
        del Rk
        log(f"  rank PSI cols {s}..{min(p,s+CH)-1}")
    uns = sorted([f for f, d in drift.items()
                  if max([v for v in (d.get("psi_rank_0515_1625"), d.get("psi_rank_1622_2326")) if v is not None] or [0]) > 0.25],
                 key=lambda f: -max([v for v in (drift[f].get("psi_rank_0515_1625"), drift[f].get("psi_rank_1622_2326")) if v is not None] or [0]))
    OUT["drift"] = {"note": "PSI vs the earlier period; NaN is its own bin so coverage change shows up. rank = within-date pct rank.",
                    "detail": drift, "unstable_rank_psi_gt_0.25": uns,
                    "unstable_level_psi_gt_0.25": sorted([f for f, d in drift.items()
                                                          if max([v for v in (d.get("psi_level_0515_1625"), d.get("psi_level_1622_2326")) if v is not None] or [0]) > 0.25])}
    log(f"  stage6 done; {len(uns)} rank-unstable")

json.dump(OUT, open(RESJ, "w"), indent=1, default=str)
log(f"wrote results/feature_audit_m022.json ({os.path.getsize(RESJ)/1e3:.0f} KB) sections={sorted(k for k in OUT)}")

# ------------------------------------------------------------------ 7 recommendation
if "7" in STAGES:
    uni = {r["feature"]: r for r in OUT["univariate"]}
    clu = OUT["clusters"]; drift = OUT["drift"]["detail"]; ctrl = OUT["controls"]["detail"]
    reps = json.load(open(os.path.join(CACHE, "reps.json")))
    cover = {f: float(np.isfinite(np.asarray(X[:, fi[f]])).mean()) for f in feats}
    # date-level (regime) features are constant within a date -> cross-sectional IC undefined by construction
    date_level = [f for f in feats if not np.isfinite(uni[f]["ic"]) and not np.isfinite(uni[f]["ic_pooled"])]
    OUT["date_level_features"] = {"note": "constant within a date, so within-date Spearman IC is undefined; "
                                          "these are conditioning/regime inputs, not rankers",
                                  "features": sorted(date_level)}

    # 7a  does EF add beyond A? residualise the y21 rank on an A-only pooled linear score, then IC the EF block
    Acand = [f for f in reps if f in A and np.isfinite(uni[f]["t"]) and cover[f] >= 0.5]
    Acand = sorted(Acand, key=lambda f: -abs(uni[f]["t"]))[:8]
    colsA = [fi[f] for f in Acand]
    RkA = within_date_rank(X, starts, colsA)
    yrank = np.empty(n, "float32")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        v = y21[a:b].astype("float64")
        yrank[a:b] = (_rank_block(v[:, None])[:, 0] / (len(v) + 1) - 0.5).astype("float32")
    RfA = np.where(np.isfinite(RkA), RkA, 0.5) - 0.5
    tr = (year >= 2005) & (year <= 2015) & floor_rows & np.isfinite(yrank)
    bA, *_ = np.linalg.lstsq(np.hstack([RfA[tr], np.ones((tr.sum(), 1), "float32")]).astype("float64"),
                             yrank[tr].astype("float64"), rcond=None)
    sA = (RfA @ bA[:-1]).astype("float64")
    del RkA, RfA
    # within-date residual of the y21 rank after the A-score (OLS per date)
    resid = np.empty(n, "float64")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        sv = sA[a:b]; yv = yrank[a:b].astype("float64")
        m = np.isfinite(sv) & np.isfinite(yv)
        r = np.full(b - a, np.nan)
        if m.sum() > 30 and np.std(sv[m]) > 0:
            sl = np.polyfit(sv[m], yv[m], 1)
            r[m] = yv[m] - (sl[0] * sv[m] + sl[1])
        resid[a:b] = r
    EFl = [f for f in feats if f in EF]
    colsEF = [fi[f] for f in EFl]
    icR, _ = date_ic(X, resid, starts, rows=floor_rows, cols=colsEF)
    icRaw = {f: uni[f]["ic"] for f in EFl}
    with np.errstate(invalid="ignore"):
        mR = np.nanmean(icR, 0); sdR = np.nanstd(icR, 0); ndR = np.isfinite(icR).sum(0)
    loR, hiR = block_ci(icR, date_ym, NDRAW)
    incr = {}
    for jj, f in enumerate(EFl):
        incr[f] = {"ic_raw": round(float(icRaw[f]), 4) if np.isfinite(icRaw[f]) else None,
                   "ic_resid_of_A": round(float(mR[jj]), 4) if np.isfinite(mR[jj]) else None,
                   "t_resid": round(float(mR[jj] / sdR[jj] * np.sqrt(max(ndR[jj], 1))), 2) if sdR[jj] > 0 else None,
                   "ci": [round(float(loR[jj]), 4), round(float(hiR[jj]), 4)] if np.isfinite(loR[jj]) else None,
                   "coverage": round(cover[f], 3),
                   "retained_share": (round(float(mR[jj] / icRaw[f]), 2)
                                      if np.isfinite(icRaw[f]) and abs(icRaw[f]) > 1e-4 and np.isfinite(mR[jj]) else None)}
    surv = sorted([f for f, d in incr.items() if d["t_resid"] is not None and abs(d["t_resid"]) >= 2
                   and d["ci"] is not None and d["ci"][0] * d["ci"][1] > 0], key=lambda f: -abs(incr[f]["t_resid"]))
    OUT["ef_incremental"] = {"a_score_features": Acand, "note": "IC of each EF feature against the within-date residual "
                             "of the y21 rank after an A-only pooled linear score (fit 2005-2015, applied throughout); "
                             "floored rows.", "detail": incr, "survivors_t2_ci_excl_0": surv}

    # 7b  ATR / size controls for the strongest EF features (the global top-20 is A-dominated)
    topEF = sorted([f for f in EFl if np.isfinite(uni[f]["t"])], key=lambda f: -abs(uni[f]["t"]))[:10]
    colsE = [fi[f] for f in topEF]
    atr_t = np.load(os.path.join(CACHE, "atr_t.npy")); sz_t = np.load(os.path.join(CACHE, "sz_t.npy"))
    ef_ctrl = {}
    for nm, tt in [("atr", atr_t), ("size", sz_t)]:
        for t in range(3):
            ic, _ = date_ic(X, y21, starts, rows=floor_rows & (tt == t), cols=colsE)
            with np.errstate(invalid="ignore"):
                m = np.nanmean(ic, 0); sd = np.nanstd(ic, 0); nd = np.isfinite(ic).sum(0)
            for jj, f in enumerate(topEF):
                ef_ctrl.setdefault(f, {"ic_all": round(float(uni[f]["ic"]), 4)})[f"{nm}_t{t+1}"] = round(float(m[jj]), 4)
                ef_ctrl[f][f"{nm}_t{t+1}_t"] = round(float(m[jj] / sd[jj] * np.sqrt(max(nd[jj], 1))), 2) if sd[jj] > 0 else None
    for f, d in ef_ctrl.items():
        s = np.sign(d["ic_all"])
        d["survives_atr"] = bool(all(np.sign(d[f"atr_t{t+1}"]) == s for t in range(3))
                                 and sum(abs(d.get(f"atr_t{t+1}_t") or 0) >= 2 for t in range(3)) >= 2)
        d["survives_size"] = bool(all(np.sign(d[f"size_t{t+1}"]) == s for t in range(3))
                                  and sum(abs(d.get(f"size_t{t+1}_t") or 0) >= 2 for t in range(3)) >= 2)
        d["survives_both"] = bool(d["survives_atr"] and d["survives_size"])
    OUT["ef_controls"] = {"features": topEF, "detail": ef_ctrl,
                          "survive_both": sorted([f for f, d in ef_ctrl.items() if d["survives_both"]])}

    # 7c  the core set
    STRUCTURAL = {"atr_pct14": "risk denominator of the production rule (score/ATR14%) and the main conditioning axis",
                  "log_dv20": "liquidity floor and cost proxy; conditions every other signal",
                  "log_mcap_pit": "PIT size; the classic conditioning variable and an EF-block anchor",
                  "beta_63": "market exposure of the basket; needed to avoid a beta-only book",
                  "idio_vol_63": "idiosyncratic risk, separates true alpha rank from noise rank",
                  "log_price": "price level ($5 floor, tick/spread regime)",
                  "hist_days": "listing age (IPO effect, and gates the long-window features)",
                  "ew_r_63d": "regime as a feature (no hard gate) - trend state of the universe",
                  "vix_pct_252": "regime as a feature - volatility state",
                  "sec_rs_21d": "industry momentum (the X block); also enforces the one-name-per-industry rule"}
    def psi_max(f):
        """Prefer the covered-rows-only rank PSI (stage 8): the headline PSI puts NaN in its own bin, so a
        feature whose coverage merely grew looks unstable when its covered values never moved."""
        cv = [x for x in (drift[f].get("psi_rank_0515_1625_covered"), drift[f].get("psi_rank_1622_2326_covered"))
              if x is not None]
        if cv:
            return max(cv)
        v = [x for x in (drift[f].get("psi_rank_0515_1625"), drift[f].get("psi_rank_1622_2326")) if x is not None]
        return max(v) if v else 0.0
    core, reasons = [], {}
    def clash(f):
        c = next((c for c in clu["clusters"] if f in c["rho_to_rep"]), None)
        return (f" [structural override: rho {abs(c['rho_to_rep'][f]):.2f} with the cluster representative "
                f"`{c['representative']}`, but coverage {cover[f]:.2f} vs {cover[c['representative']]:.2f} and it is the "
                f"conditioning axis the production rule needs]") if c else ""
    for f in STRUCTURAL:
        if f in fi:
            core.append(f); reasons[f] = "STRUCTURAL - " + STRUCTURAL[f] + clash(f)
    evid = []
    for f in reps:
        if f in core or f in date_level:
            continue
        u = uni[f]
        if not np.isfinite(u["t"]):
            continue
        ok_cov = cover[f] >= 0.30
        ok_t = abs(u["t"]) >= 2.0
        ok_ci = u["ci_lo"] * u["ci_hi"] > 0
        ok_yr = float(u["yrs_pos"].split("/")[0]) / max(1.0, float(u["yrs_pos"].split("/")[1])) >= 0.55 or \
                float(u["yrs_pos"].split("/")[0]) / max(1.0, float(u["yrs_pos"].split("/")[1])) <= 0.45
        ok_psi = psi_max(f) <= 0.25
        if ok_cov and ok_t and ok_ci and ok_yr:
            evid.append((abs(u["t"]), f, ok_psi))
    evid.sort(reverse=True)
    for tt, f, ok_psi in evid:
        if len(core) >= 40:
            break
        u = uni[f]
        blk = "A" if f in A else "EF"
        why = f"{blk} | IC {u['ic']:+.4f} (t {u['t']:+.1f}, {u['yrs_pos']} yrs, CI [{u['ci_lo']:+.4f},{u['ci_hi']:+.4f}])"
        why += f", cov {cover[f]:.2f}"
        if f in ctrl and ctrl[f].get("survives_both"):
            why += ", survives ATR+size"
        if not ok_psi:
            why += f", WATCH covered-rank-PSI {psi_max(f):.2f}"
        hp = u.get("horizon_profile")
        if hp:
            why += f", {hp} in horizon"
        core.append(f); reasons[f] = why
    # guarantee the event/fundamental carriers that survive the residual-of-A test get a seat
    for f in surv[:6]:
        if len(core) >= 40:
            break
        if f not in core and f not in clu["dropped_features"]:
            core.append(f)
            reasons[f] = (f"EF | incremental over A: resid IC {incr[f]['ic_resid_of_A']:+.4f} "
                          f"(t {incr[f]['t_resid']:+.1f}), cov {cover[f]:.2f}")
    drops = []
    for f in feats:
        if f in core:
            continue
        u = uni.get(f, {})
        if f in clu["dropped_features"]:
            cl = next((c for c in clu["clusters"] if f in c["rho_to_rep"]), None)
            drops.append({"feature": f, "reason": f"redundant: |rho| {abs(cl['rho_to_rep'][f]):.2f} with {cl['representative']}" if cl else "redundant cluster member"})
        elif f in date_level:
            drops.append({"feature": f, "reason": "date-level: constant within a date, no cross-sectional IC (kept only where named structural)"})
        elif cover.get(f, 1.0) < 0.30:
            im = OUT["ef_informative_missingness"].get(f, {})
            drops.append({"feature": f, "reason": f"coverage {cover[f]:.2f} < 0.30" +
                          (f"; missingness rank gap {im['mean_rank_gap_missing_minus_covered']:+.4f} (t {im['t']:+.1f}) -> carried by fund_covered/ear_recent instead" if im else "")})
        elif np.isfinite(u.get("t", np.nan)) and abs(u["t"]) < 2.0:
            drops.append({"feature": f, "reason": f"no univariate signal: IC {u['ic']:+.4f}, t {u['t']:+.1f}"})
        else:
            drops.append({"feature": f, "reason": f"below the 40-feature cap (IC {u.get('ic', float('nan')):+.4f}, t {u.get('t', float('nan')):+.1f})"})

    # 7d  data-criticality order
    def src(f):
        if f in ("ear", "ear5", "abn_vol_ear", "days_since_ear", "ear_recent"):
            return "SEC 8-K item 2.02 (earnings reaction)"
        if f.endswith("_8k_90"):
            return "SEC 8-K full index (item flags)"
        if f in ("ins_net_90", "ins_nbuy_90"):
            return "SEC Form 4 (insider)"
        if f in EF:
            return "SEC XBRL companyfacts (PIT fundamentals)"
        if f in ("days_since_earn", "exp_days_to_earn", "earn_window", "earn_recent", "earn_covered"):
            return "earnings calendar (panel)"
        if f.startswith("sec_"):
            return "sector map x price panel"
        if f.startswith("ew_") or f in ("breadth_50", "breadth_200", "disp_21", "share_up_1d", "newhigh_share"):
            return "EW index (derived from the price panel)"
        if f.startswith("spy_") or f.startswith("vix"):
            return "SPY / VIX series"
        return "price/volume panel (TradingView)"
    crit = {}
    for f in core:
        s = src(f)
        c = crit.setdefault(s, {"n_core_features": 0, "features": [], "sum_abs_ic": 0.0, "min_coverage": 1.0})
        c["n_core_features"] += 1; c["features"].append(f)
        v = uni.get(f, {}).get("ic")
        if v is not None and np.isfinite(v):
            c["sum_abs_ic"] += abs(v)
        c["min_coverage"] = min(c["min_coverage"], round(cover.get(f, 1.0), 3))
    order = sorted(crit.items(), key=lambda kv: -(kv[1]["n_core_features"] * (1.0 + kv[1]["sum_abs_ic"] * 20)
                                                  * (2.0 - kv[1]["min_coverage"])))
    OUT["recommendation"] = {
        "core_set": core, "n_core": len(core), "reasons": reasons,
        "core_by_block": {"A": [f for f in core if f in A], "EF": [f for f in core if f in EF]},
        "drop": drops, "n_drop": len(drops),
        "data_criticality": [{"rank": i + 1, "source": k, **v} for i, (k, v) in enumerate(order)],
        "rules": ["structural conditioning features kept by name (trees need them even at IC~0)",
                  "then cluster representatives with |t|>=2, month-block CI excluding 0, coverage>=0.30",
                  "then up to 6 EF features that keep signal against the residual of an A-only score",
                  "cap 40"],
    }
    log(f"  stage7 done; core {len(core)} (A {len(OUT['recommendation']['core_by_block']['A'])} / "
        f"EF {len(OUT['recommendation']['core_by_block']['EF'])}), EF-incremental survivors {len(surv)}")
    json.dump(OUT, open(RESJ, "w"), indent=1, default=str)
    log("re-wrote results/feature_audit_m022.json with stage 7")

# ------------------------------------------------------------------ 8 PSI without the NaN bin (coverage vs true drift)
if "8" in STAGES:
    per = {"p1": (year >= 2005) & (year <= 2015), "p2": (year >= 2016) & (year <= 2025),
           "p2a": (year >= 2016) & (year <= 2022), "p2b": (year >= 2023)}
    drift = OUT["drift"]["detail"]
    cover_p = {}
    for f in feats:
        col = np.asarray(X[:, fi[f]]); ok = np.isfinite(col)
        cover_p[f] = {k: round(float(ok[m].mean()), 3) for k, m in per.items()}
        a = psi(col[per["p1"]], col[per["p2"]], nan_bin=False)
        b = psi(col[per["p2a"]], col[per["p2b"]], nan_bin=False)
        drift[f]["psi_level_0515_1625_covered"] = None if a is None or not np.isfinite(a) else round(float(a), 3)
        drift[f]["psi_level_1622_2326_covered"] = None if b is None or not np.isfinite(b) else round(float(b), 3)
    CH = 25
    for st in range(0, p, CH):
        cols = list(range(st, min(p, st + CH)))
        Rk = within_date_rank(X, starts, cols)
        for jj, j in enumerate(cols):
            f = feats[j]; r = Rk[:, jj]
            a = psi(r[per["p1"]], r[per["p2"]], nan_bin=False)
            b = psi(r[per["p2a"]], r[per["p2b"]], nan_bin=False)
            drift[f]["psi_rank_0515_1625_covered"] = None if a is None or not np.isfinite(a) else round(float(a), 3)
            drift[f]["psi_rank_1622_2326_covered"] = None if b is None or not np.isfinite(b) else round(float(b), 3)
        del Rk
        log(f"  covered-only rank PSI cols {st}..{min(p,st+CH)-1}")

    def mx(f, keys):
        v = [drift[f].get(k) for k in keys]
        v = [x for x in v if x is not None]
        return max(v) if v else 0.0
    rows = []
    for f in feats:
        raw = mx(f, ("psi_rank_0515_1625", "psi_rank_1622_2326"))
        cvd = mx(f, ("psi_rank_0515_1625_covered", "psi_rank_1622_2326_covered"))
        dcov = cover_p[f]["p2"] - cover_p[f]["p1"]
        drift[f]["coverage_p1_0515"] = cover_p[f]["p1"]; drift[f]["coverage_p2_1625"] = cover_p[f]["p2"]
        drift[f]["psi_rank_max_raw"] = round(raw, 3); drift[f]["psi_rank_max_covered"] = round(cvd, 3)
        drift[f]["drift_verdict"] = ("stable" if cvd <= 0.10 and raw <= 0.25 else
                                     "coverage-driven only" if cvd <= 0.10 else
                                     "true distribution drift" if cvd > 0.25 else "mild drift")
        rows.append((f, raw, cvd, dcov, drift[f]["drift_verdict"]))
    OUT["drift"]["coverage_note"] = ("The headline PSI puts NaN in its own bin, so any feature whose coverage grew "
        "registers as 'unstable' even when the covered values never moved. The *_covered columns repeat the PSI on "
        "covered rows only; drift_verdict compares the two.")
    OUT["drift"]["true_drift_covered_psi_gt_0.25"] = sorted([f for f, _, c, _, _ in rows if c > 0.25], key=lambda f: -drift[f]["psi_rank_max_covered"])
    OUT["drift"]["coverage_driven_only"] = sorted([f for f, r, c, _, _ in rows if r > 0.25 and c <= 0.10])
    OUT["drift"]["coverage_shift"] = {f: {"p1_2005_2015": cover_p[f]["p1"], "p2_2016_2025": cover_p[f]["p2"],
                                          "delta": round(cover_p[f]["p2"] - cover_p[f]["p1"], 3)}
                                      for f in feats if abs(cover_p[f]["p2"] - cover_p[f]["p1"]) > 0.05}
    log(f"  stage8 done; true drift {len(OUT['drift']['true_drift_covered_psi_gt_0.25'])}, "
        f"coverage-driven only {len(OUT['drift']['coverage_driven_only'])}")
    json.dump(OUT, open(RESJ, "w"), indent=1, default=str)
    log("re-wrote results/feature_audit_m022.json with stage 8")

# ------------------------------------------------------------------ 9 recency: is the core set still working?
if "9" in STAGES:
    rec = OUT["recommendation"]; uni = {r["feature"]: r for r in OUT["univariate"]}
    ic = ICS["y21_floored"]
    WINS = [("early", 2005, 2009), ("mid", 2010, 2015), ("late", 2016, 2021), ("recent", 2022, 2025)]
    out = {}
    for f in rec["core_set"]:
        j = feats.index(f)
        row = {}
        for nm, a, b in WINS:
            m = (date_year >= a) & (date_year <= b)
            v = ic[m, j]
            nfin = int(np.isfinite(v).sum())
            if nfin < 30:
                row[nm] = None; continue
            with np.errstate(invalid="ignore"):
                mu = float(np.nanmean(v)); sd = float(np.nanstd(v))
            row[nm] = {"ic": round(mu, 4), "t": round(mu / sd * np.sqrt(nfin), 2) if sd > 0 else None, "dates": nfin}
        if row.get("recent") and row.get("late"):
            row["recent_vs_late"] = round(row["recent"]["ic"] - row["late"]["ic"], 4)
            row["flips_sign"] = bool(np.sign(row["recent"]["ic"]) != np.sign(uni[f]["ic"]))
        out[f] = row
    faded = sorted([f for f, r in out.items() if r.get("flips_sign")],
                   key=lambda f: -abs(out[f]["recent_vs_late"]))
    # the same for the stage-5 linear score
    sc = np.load(os.path.join(CACHE, "score.npy"))
    te = floor_rows
    icS, _ = date_ic(np.where(te, sc, np.nan)[:, None], y21, starts, rows=te)
    srow = {}
    for nm, a, b in WINS:
        m = (date_year >= a) & (date_year <= b)
        v = icS[m, 0]; nfin = int(np.isfinite(v).sum())
        if nfin < 30:
            srow[nm] = None; continue
        with np.errstate(invalid="ignore"):
            mu = float(np.nanmean(v)); sd = float(np.nanstd(v))
        srow[nm] = {"ic": round(mu, 4), "t": round(mu / sd * np.sqrt(nfin), 2) if sd > 0 else None, "dates": nfin}
    OUT["recency"] = {"windows": [f"{n} {a}-{b}" for n, a, b in WINS],
                      "note": "Per-feature mean IC (floored, y21) by era. 'early/mid' are in-sample for the F block "
                              "only where coverage exists; a feature that flips sign in 2022-2025 is a live risk for "
                              "the 2025-09-> acceptance window, which this lane never touches.",
                      "core": out, "sign_flippers_recent": faded, "linear_score": srow}
    log(f"  stage9 done; {len(faded)} core features flip sign in 2022-2025; "
        f"score recent IC {srow.get('recent', {}).get('ic') if srow.get('recent') else 'na'}")
    json.dump(OUT, open(RESJ, "w"), indent=1, default=str)
    log("re-wrote results/feature_audit_m022.json with stage 9")
