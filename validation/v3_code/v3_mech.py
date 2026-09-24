#!/usr/bin/env python3
"""Lane V3 — V3-2: test Lane U's mechanism claim that a rank-scale score divided by ATR
degenerates into a low-volatility sort.

Decisive experiment: take the INCUMBENT's own predictions and apply a strictly monotone
within-date transform (percentile rank). Spearman IC is invariant by construction, so any
change in the production-rule economics is caused by the score SCALE alone, not by content.

Also measures, per configuration, the dispersion of the score relative to the dispersion of
1/ATR, and the within-date rank correlation between the selection score ra = pred/ATR and
-ATR (how much of the ordering is just "low volatility").

Output: validation/v3_mech.json
"""
import json, os, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_us import (load_eval, read_pred, derive, per_date_ic, month_block_boot,
                   rule_block, LN1E7, ACCEPT, PROD, log)

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
OUT = os.path.join(ROOT, "validation", "v3_mech.json")


def floored_pooled(preds, ev, emax):
    p = ev.merge(preds, on=["fdate", "symbol"], how="inner")
    p = p[(p.fdate <= emax) & (p.fdate < ACCEPT) & (p.daily == 0)]
    f = p[p.y.notna() & (p.log_dv20 >= LN1E7)].copy()
    f["ra"] = f.pred / f.atr_pct14.clip(lower=0.01)
    return f


def dispersion(f):
    """Within-date dispersion of the score and of 1/ATR, summarised over dates."""
    g = f.groupby("fdate")
    q = g.pred.quantile(0.99) / g.pred.quantile(0.50)
    inv = 1.0 / f.atr_pct14.clip(lower=0.01)
    fi = f.assign(inv=inv)
    gi = fi.groupby("fdate")
    qi = gi.inv.quantile(0.99) / gi.inv.quantile(0.50)
    # sign-safe alternative: interquantile spread scaled by the median absolute level
    sp = (g.pred.quantile(0.99) - g.pred.quantile(0.50)) / g.pred.std()
    spi = (gi.inv.quantile(0.99) - gi.inv.quantile(0.50)) / gi.inv.std()
    return {"pred_p99_over_p50_median": float(q.replace([np.inf, -np.inf], np.nan).median()),
            "invatr_p99_over_p50_median": float(qi.median()),
            "pred_p99_minus_p50_over_sd_median": float(sp.median()),
            "invatr_p99_minus_p50_over_sd_median": float(spi.median()),
            "pred_min": float(f.pred.min()), "pred_max": float(f.pred.max()),
            "pred_share_negative": float((f.pred < 0).mean())}


def rho_ra_vs_negatr(f, sample_dates=120, seed=3):
    """Within-date Spearman between the selection score ra and -ATR, on a random sample of dates."""
    dts = pd.Series(f.fdate.unique())
    rng = np.random.RandomState(seed)
    pick = dts.iloc[np.sort(rng.choice(len(dts), min(sample_dates, len(dts)), replace=False))]
    out = []
    for d in pick:
        g = f[f.fdate == d]
        if len(g) < 31:
            continue
        a = g.ra.rank().values
        b = (-g.atr_pct14).rank().values
        a = a - a.mean(); b = b - b.mean()
        den = np.sqrt((a * a).sum() * (b * b).sum())
        if den > 0:
            out.append(float((a * b).sum() / den))
    return {"n_dates": len(out), "mean_rho_ra_vs_negATR": float(np.mean(out)),
            "median_rho_ra_vs_negATR": float(np.median(out))}


def main():
    ev = load_eval()
    inc = read_pred("xgb_A")
    emax = inc.fdate.max()
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "emax": str(emax.date())}, "configs": {}}

    # --- the monotone-transform experiment on the incumbent's own predictions
    f_inc = floored_pooled(inc, ev, emax)
    ic_raw = per_date_ic(f_inc)
    m_raw, p_raw, _, top_raw = rule_block(f_inc, PROD)

    f_rk = f_inc.copy()
    f_rk["pred"] = f_rk.groupby("fdate").pred.rank(pct=True)
    f_rk["ra"] = f_rk.pred / f_rk.atr_pct14.clip(lower=0.01)
    ic_rk = per_date_ic(f_rk)
    m_rk, p_rk, _, top_rk = rule_block(f_rk, PROD)

    common = ic_raw.index.intersection(ic_rk.index)
    out["monotone_transform_test"] = {
        "description": "xgb_A predictions replaced by their within-date percentile rank; "
                       "Spearman IC is invariant by construction, the production rule is not",
        "ic_raw": float(ic_raw.mean()), "ic_rankscaled": float(ic_rk.mean()),
        "ic_max_abs_date_diff": float(np.abs(ic_raw.loc[common] - ic_rk.loc[common]).max()),
        "prod_excess_raw_pct": m_raw["excess_mean_pct"],
        "prod_excess_rankscaled_pct": m_rk["excess_mean_pct"],
        "prod_excess_rankscaled_ci_pct": m_rk["excess_ci_pct"],
        "median_atr_raw_pct": m_raw["median_atr_pct"],
        "median_atr_rankscaled_pct": m_rk["median_atr_pct"],
        "paired_delta_excess_pct": float((p_rk.ex - p_raw.ex).mean() * 100),
        "paired_delta_ci_pct": [x * 100 for x in month_block_boot(p_rk.ex - p_raw.ex)],
        "list_overlap_mean": float(np.mean([
            len(a & b) / 10.0 for a, b in zip(
                top_raw.groupby("fdate").symbol.apply(set).sort_index().values,
                top_rk.groupby("fdate").symbol.apply(set).sort_index().values)])),
    }

    # --- per-configuration scale diagnostics
    for name in ["xgb_A", "ens_5", "ens_A_AEF", "xgb_A_mom", "xgb_A_hl4", "xgb_A_3seed"]:
        p = derive(name, ev) if name in ("ens_5", "ens_A_AEF", "xgb_A_mom", "xgb_A_3seed") else read_pred(name)
        f = floored_pooled(p, ev, emax)
        m, _, _, top = rule_block(f, PROD)
        out["configs"][name] = {
            "median_atr_of_picks_pct": m["median_atr_pct"],
            "mean_atr_of_picks_pct": m["mean_atr_pct"],
            "prod_excess_pct": m["excess_mean_pct"],
            "dispersion": dispersion(f),
            "rho": rho_ra_vs_negatr(f),
        }
        log(f"{name}: medATR {m['median_atr_pct']:.2f}% rho(ra,-ATR) {out['configs'][name]['rho']['mean_rho_ra_vs_negATR']:+.3f}")
        del p, f, top

    # universe ATR for reference
    f = floored_pooled(inc, ev, emax)
    out["universe_median_atr_pct"] = float(f.atr_pct14.median() * 100)
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
