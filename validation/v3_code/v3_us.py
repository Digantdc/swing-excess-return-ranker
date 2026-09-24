#!/usr/bin/env python3
"""Lane V3 — independent replication of M-022 v2 Part A (US).

Written from the SPEC/report DEFINITIONS only; code/wf_m022*.py is NOT imported.
Covers V3-1 (IC + production-rule excess + paired CIs), V3-2 (rank-scale mechanism),
V3-3 (S3h + daily-era turnover).

Outputs: validation/v3_us_raw.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
DS = os.path.join(ROOT, "data", "dataset_m022.parquet")
PRED = os.path.join(ROOT, "validation", "wf_preds")
OUT = os.path.join(ROOT, "validation", "v3_us_raw.json")

ACCEPT = pd.Timestamp("2025-09-01")
LN1E7 = float(np.log(1e7))
LN1E8 = float(np.log(1e8))
COST = 0.0025
HEDGE_COST = 0.0005
H = 21
ANN = 252.0 / H
NB = 400


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


# ---------------------------------------------------------------- statistics (my own)
def spearman_pairs(x, y):
    """Spearman rho via Pearson on average ranks (handles ties like scipy's spearmanr)."""
    rx = pd.Series(x).rank().values
    ry = pd.Series(y).rank().values
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
    return float((rx * ry).sum() / den) if den > 0 else np.nan


def per_date_ic(f, min_n=31):
    """Per-formation-date Spearman IC between pred and y. min_n = strictly more than 30 rows."""
    out = {}
    for fd, g in f.groupby("fdate", sort=True):
        if len(g) >= min_n:
            out[fd] = spearman_pairs(g.pred.values, g.y.values)
    s = pd.Series(out).dropna()
    s.index = pd.DatetimeIndex(s.index)
    return s.sort_index()


def month_block_boot(series, nb=NB, seed=7):
    """Month-block bootstrap of the mean: resample calendar months with replacement,
    concatenate the drawn months' observations, take the pooled mean; 2.5/97.5 percentiles."""
    s = series.dropna()
    if len(s) < 10:
        return [float("nan"), float("nan")]
    per = s.index.to_period("M")
    blocks = [s.values[per == m] for m in per.unique()]
    rng = np.random.RandomState(seed)
    nblk = len(blocks)
    draws = np.empty(nb)
    for i in range(nb):
        pick = rng.randint(0, nblk, nblk)
        draws[i] = np.concatenate([blocks[j] for j in pick]).mean()
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def boot_multi(series, seeds=(7, 101, 202, 303, 404)):
    return {str(sd): month_block_boot(series, seed=sd) for sd in seeds}


def paired_boot(a, b, seed=7):
    a, b = a.dropna(), b.dropna()
    idx = a.index.intersection(b.index)
    if len(idx) < 10:
        return None
    d = a.loc[idx] - b.loc[idx]
    return {"mean": float(d.mean()), "ci": month_block_boot(d, seed=seed),
            "n_dates": int(len(idx)), "ci_seeds": boot_multi(d)}


def maxdd_staggered(rets, nslot=4):
    r = np.asarray(rets, "float64")
    r = r[~np.isnan(r)]
    if len(r) < nslot * 3:
        return None
    n = min(len(r[s::nslot]) for s in range(nslot))
    curves = np.vstack([np.cumprod(1.0 + r[s::nslot][:n]) for s in range(nslot)])
    v = curves.mean(axis=0)
    peak = np.maximum.accumulate(v)
    return float((v / peak - 1.0).min() * 100)


# ---------------------------------------------------------------- selection rules
def _pick(df, col, k):
    """Sort by col descending within date, keep the first name of each sector, take k."""
    d = df.sort_values(["fdate", col], ascending=[True, False], kind="mergesort")
    return d.groupby("fdate", group_keys=False, sort=False).apply(
        lambda g: g.drop_duplicates("sector").head(k), include_groups=True)


def select(f, rule):
    if rule == "top10_ra_sector":
        return _pick(f, "ra", 10)
    if rule == "top5_ra_sector":
        return _pick(f, "ra", 5)
    if rule == "top10_ra_floor100":
        return _pick(f[f.log_dv20 >= LN1E8], "ra", 10)
    if rule == "top10_ra_margin":
        g = f[(f.pred > 0) & (f.groupby("fdate").pred.rank(pct=True) >= 0.8)]
        return _pick(g, "ra", 10)
    if rule == "top10_rankblend":
        g = f.assign(blend=f.groupby("fdate").pred.rank(pct=True)
                     - 0.5 * f.groupby("fdate").atr_pct14.rank(pct=True))
        return _pick(g, "blend", 10)
    raise ValueError(rule)


def date_stats(top):
    beta = top.beta_63.clip(0, 3).fillna(1.0)
    t = top.assign(vs=top.raw - top.spy, vsb=top.raw - beta * top.spy)
    return t.groupby("fdate").agg(ex=("y", "mean"), med=("y", "median"), raw=("raw", "mean"),
                                  spy=("spy", "first"), vs=("vs", "mean"), vsb=("vsb", "mean"),
                                  atr=("atr_pct14", "median"), n=("y", "size"))


def rule_block(f, rule):
    top = select(f, rule)
    p = date_stats(top)
    net = p.raw - COST
    spyt = p.spy
    hedge = spyt + p.vsb - COST - HEDGE_COST
    hx = hedge - spyt
    yrs_vs = p.groupby(p.index.year).vs.mean()
    yrs_h = hx.groupby(hx.index.year).mean()
    m = {
        "dates": int(len(p)), "n_per_date": float(p.n.mean()),
        "excess_mean_pct": float(p.ex.mean() * 100),
        "excess_ci_pct": [x * 100 for x in month_block_boot(p.ex)],
        "excess_ci_seeds_pct": {k: [x * 100 for x in v] for k, v in boot_multi(p.ex).items()},
        "excess_median_pct": float(p.med.median() * 100),
        "share_neg": float((top.y < 0).mean()),
        "p05_pct": float(top.y.quantile(0.05) * 100),
        "median_atr_pct": float(p.atr.median() * 100),
        "mean_atr_pct": float(top.atr_pct14.mean() * 100),
        "vs_spy_pct": float(p.vs.mean() * 100),
        "vs_spy_beta_adj_pct": float(p.vsb.mean() * 100),
        "years_vs_spy_pos": int((yrs_vs > 0).sum()), "n_years": int(len(yrs_vs)),
        "book_ann_net_pct": float(net.mean() * ANN * 100),
        "spy_ann_pct": float(spyt.mean() * ANN * 100),
        "book_sharpe_tranche": float(net.mean() / net.std() * np.sqrt(ANN)),
        "spy_sharpe_tranche": float(spyt.mean() / spyt.std() * np.sqrt(ANN)),
        "hedge_ann_pct": float(hedge.mean() * ANN * 100),
        "hedge_sharpe_tranche": float(hedge.mean() / hedge.std() * np.sqrt(ANN)),
        "hedge_maxdd_pct": maxdd_staggered(hedge.values),
        "spy_maxdd_pct": maxdd_staggered(spyt.values),
        "book_maxdd_pct": maxdd_staggered(net.values),
        "hedge_minus_spy_pct": float(hx.mean() * 100),
        "hedge_minus_spy_ci_pct": [x * 100 for x in month_block_boot(hx)],
        "hedge_minus_spy_ci_seeds_pct": {k: [x * 100 for x in v] for k, v in boot_multi(hx).items()},
        "hedge_years_pos": int((yrs_h > 0).sum()), "hedge_dates": int(hx.notna().sum()),
        "hedge_years_detail": {str(k): round(float(v) * 100, 3) for k, v in yrs_h.items()},
    }
    return m, p, hx, top


def turnover(fd, rule):
    if len(fd) == 0:
        return None
    top = select(fd, rule)
    lists = top.groupby("fdate").symbol.apply(set).sort_index()
    if len(lists) < 3:
        return None
    ov = []
    for a, b in zip(lists.values[:-1], lists.values[1:]):
        k = min(len(a), len(b))
        if k:
            ov.append(len(a & b) / k)
    return {"dates": int(len(lists)), "overlap_pct": float(np.mean(ov) * 100),
            "turnover_pct": float(100 - np.mean(ov) * 100)}


# ---------------------------------------------------------------- data
def load_eval():
    cols = ["fdate", "symbol", "sector", "daily", "y21", "r_o1_c21", "spy_ret_21",
            "atr_pct14", "beta_63", "log_dv20", "mae_21", "r_12_1"]
    t = pq.read_table(DS, columns=cols)
    d = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    d = d.rename(columns={"y21": "y", "r_o1_c21": "raw", "spy_ret_21": "spy", "mae_21": "mae"})
    return d


def read_pred(name):
    p = os.path.join(PRED, f"{name}.parquet")
    return pd.read_parquet(p) if os.path.exists(p) else None


def derive(name, ev):
    """Rebuild the derived configurations from their member predictions — independently of
    the developer's saved derived parquets (which are compared against afterwards)."""
    if name == "xgb_A_3seed":
        ms = ["xgb_A", "xgb_A_seed11", "xgb_A_seed23"]
        op = "mean_raw"
    elif name == "ens_A_AEF":
        ms = ["xgb_A", "xgb_AEF"]
        op = "mean_rank"
    elif name == "ens_5":
        ms = ["xgb_A", "xgb_AEF", "ridge_AEF", "xgb_AEF_y42", "xgb_AEF_y10"]
        op = "mean_rank"
    elif name == "xgb_A_mom":
        base = read_pred("xgb_A").merge(ev[["fdate", "symbol", "r_12_1"]], on=["fdate", "symbol"], how="inner")
        g = base.groupby("fdate")
        base["pred"] = 0.5 * g.pred.rank(pct=True) + 0.5 * g.r_12_1.rank(pct=True)
        return base[["fdate", "symbol", "pred"]].dropna()
    else:
        raise ValueError(name)
    b = read_pred(ms[0]).rename(columns={"pred": "p0"})
    for i, m in enumerate(ms[1:], 1):
        b = b.merge(read_pred(m).rename(columns={"pred": f"p{i}"}), on=["fdate", "symbol"], how="inner")
    cols = [f"p{i}" for i in range(len(ms))]
    if op == "mean_rank":
        g = b.groupby("fdate")
        b["pred"] = np.mean([g[c].rank(pct=True).values for c in cols], axis=0)
    else:
        b["pred"] = b[cols].mean(axis=1)
    return b[["fdate", "symbol", "pred"]].dropna()


RULES = ["top10_ra_sector", "top10_ra_margin", "top10_rankblend", "top10_ra_floor100", "top5_ra_sector"]
PROD = "top10_ra_sector"


def eval_config(preds, ev, emax, rules=RULES):
    p = ev.merge(preds, on=["fdate", "symbol"], how="inner")
    p = p[p.fdate <= emax]
    res, ser = {}, {}
    for era, sub in (("pooled", p[(p.fdate < ACCEPT) & (p.daily == 0)]),
                     ("accept", p[p.fdate >= ACCEPT])):
        f = sub[sub.y.notna() & (sub.log_dv20 >= LN1E7)].copy()
        if len(f) == 0:
            continue
        f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
        ics = per_date_ic(f)
        yic = ics.groupby(ics.index.year).mean()
        e = {"ic_mean": float(ics.mean()), "ic_ci": month_block_boot(ics),
             "ic_ci_seeds": boot_multi(ics),
             "ic_std": float(ics.std()), "icir": float(ics.mean() / max(ics.std(), 1e-9)),
             "dates": int(len(ics)), "rows": int(len(f)),
             "ic_years_pos": int((yic > 0).sum()), "ic_n_years": int(len(yic)),
             "ic_by_year": {str(k): round(float(v), 4) for k, v in yic.items()},
             "rules": {}}
        s = {"ic": ics, "rules": {}}
        for r in rules:
            m, pdm, hx, top = rule_block(f, r)
            e["rules"][r] = m
            s["rules"][r] = {"ex": pdm.ex, "vs": pdm.vs, "vsb": pdm.vsb, "hx": hx}
        res[era] = e
        ser[era] = s
    fd = p[(p.fdate >= ACCEPT) & (p.daily == 1)]
    fd = fd[fd.y.notna() & (fd.log_dv20 >= LN1E7)].copy()
    if len(fd):
        fd["ra"] = fd.pred / fd.atr_pct14.clip(lower=0.01)
        res["turnover"] = {r: turnover(fd, r) for r in rules}
        res["turnover"]["daily_dates"] = int(fd.fdate.nunique())
    res["n_rows_pooled"] = int(((p.fdate < ACCEPT) & (p.daily == 0)).sum())
    return res, ser


def main():
    t0 = time.time()
    log("loading eval columns")
    ev = load_eval()
    log(f"eval rows {len(ev):,}")
    inc = read_pred("xgb_A")
    emax = inc.fdate.max()
    log(f"emax = {emax.date()}")

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "lane": "V3",
                    "independent_of": "code/wf_m022.py, code/wf_m022_v2.py (not imported)",
                    "emax": str(emax.date()), "boot": "month-block, 400 draws, seeds 7/101/202/303/404"},
           "configs": {}, "derived_vs_developer": {}}

    targets = ["xgb_A", "ens_5", "xgb_A_hl4", "xgb_A_3seed"]
    extra = ["xgb_AEF_hl4", "xgb_A_hl8", "ens_A_AEF", "xgb_A_mom", "xgb_A_seed11", "xgb_A_seed23"]
    series = {}
    for name in targets + extra:
        if name in ("ens_5", "xgb_A_3seed", "ens_A_AEF", "xgb_A_mom"):
            p = derive(name, ev)
            dev = read_pred(name)
            if dev is not None:
                j = p.merge(dev.rename(columns={"pred": "dev"}), on=["fdate", "symbol"], how="outer")
                out["derived_vs_developer"][name] = {
                    "my_rows": int(len(p)), "dev_rows": int(len(dev)),
                    "matched": int((j.pred.notna() & j.dev.notna()).sum()),
                    "unmatched": int((j.pred.isna() | j.dev.isna()).sum()),
                    "max_abs_diff": float(np.nanmax(np.abs(j.pred - j.dev))) if len(j) else None,
                    "corr": float(j[["pred", "dev"]].dropna().corr().iloc[0, 1]),
                }
                del j
            del dev
        else:
            p = read_pred(name)
            if p is None:
                log(f"skip {name}")
                continue
        r, s = eval_config(p, ev, emax)
        out["configs"][name] = r
        series[name] = s
        log(f"{name}: IC {r['pooled']['ic_mean']:+.5f} | prod excess {r['pooled']['rules'][PROD]['excess_mean_pct']:+.4f}%")
        del p

    # paired differences vs the incumbent
    for name in out["configs"]:
        if name == "xgb_A":
            continue
        pv = {"ic": paired_boot(series[name]["pooled"]["ic"], series["xgb_A"]["pooled"]["ic"])}
        for r in RULES:
            pv[f"excess_{r}"] = paired_boot(series[name]["pooled"]["rules"][r]["ex"],
                                            series["xgb_A"]["pooled"]["rules"][r]["ex"])
            pv[f"hedge_{r}"] = paired_boot(series[name]["pooled"]["rules"][r]["hx"],
                                           series["xgb_A"]["pooled"]["rules"][r]["hx"])
        out["configs"][name]["paired_vs_incumbent"] = pv

    # rule-swap legs on the champion
    base = series["xgb_A"]["pooled"]["rules"][PROD]["ex"]
    tv = out["configs"]["xgb_A"]["turnover"]
    out["rule_swap"] = {}
    for r in RULES:
        if r == PROD:
            continue
        d = paired_boot(series["xgb_A"]["pooled"]["rules"][r]["ex"], base)
        t = (tv.get(r) or {}).get("turnover_pct")
        t0r = (tv.get(PROD) or {}).get("turnover_pct")
        out["rule_swap"][r] = {"d": d, "turnover_pct": t, "prod_turnover_pct": t0r,
                               "drop_points": None if t is None else float(t0r - t),
                               "excess_not_lower": bool(d and d["ci"][1] > 0),
                               "turnover_lower_by_10": bool(t is not None and (t0r - t) >= 10.0)}

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT} in {time.time()-t0:.0f}s")


if __name__ == "__main__":
    main()
