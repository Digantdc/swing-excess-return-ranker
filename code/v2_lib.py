"""LANE V2 shared helpers — independent of the developer's code paths."""
import json, os
import numpy as np, pandas as pd
from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[1])
FLOOR = float(np.log(1e7)); COST = 0.0025; ACCEPT_FROM = pd.Timestamp("2025-09-01")
EVAL_COLS = ["fdate","symbol","sector","daily","matured_21","matured_42","y21","y21_c0","y10","y42",
             "r_o1_c21","r_o1_c10","r_o1_c42","r_c0_c21","spy_ret_21","spy_ret_10","spy_ret_42",
             "ew_ret_21","log_dv20","atr_pct14","beta_63","mae_21","mfe_21","log_price","log_mcap_pit",
             "days_since_earn","ew_r_63d","vix","vix_pct_252","entry_gap","entry_open","n_fwd_bars"]
def load_eval(cols=None):
    return pd.read_parquet(os.path.join(ROOT,"data","dataset_m022.parquet"), columns=cols or EVAL_COLS)
def load_pred(cfg):
    return pd.read_parquet(os.path.join(ROOT,"validation","wf_preds",f"{cfg}.parquet"))
def spearman_ic(g):
    # rank IC computed from scratch (average ranks, Pearson on ranks)
    a = g["pred"].values; b = g["y"].values
    m = np.isfinite(a) & np.isfinite(b)
    if m.sum() <= 30: return np.nan
    ra = pd.Series(a[m]).rank().values; rb = pd.Series(b[m]).rank().values
    ra = ra - ra.mean(); rb = rb - rb.mean()
    den = np.sqrt((ra*ra).sum()*(rb*rb).sum())
    return float((ra*rb).sum()/den) if den > 0 else np.nan
def per_date_ic(f):
    return f.groupby("fdate").apply(spearman_ic, include_groups=False).dropna()
def month_block_boot(per, nb=2000, seed=7):
    per = per.dropna()
    if len(per) < 10: return (np.nan, np.nan)
    mo = per.index if isinstance(per.index, pd.PeriodIndex) else per.index.to_period("M")
    groups = [per[mo==m].values for m in mo.unique()]
    rng = np.random.RandomState(seed); out = np.empty(nb)
    for i in range(nb):
        pick = rng.randint(0, len(groups), len(groups))
        out[i] = np.concatenate([groups[j] for j in pick]).mean()
    return (float(np.percentile(out,2.5)), float(np.percentile(out,97.5)))
def paired_month_block(a, b, nb=2000, seed=7):
    """a,b: per-date Series on the same index. Returns mean diff and CI of (a-b)."""
    idx = a.index.intersection(b.index); d = (a.loc[idx]-b.loc[idx]).dropna()
    lo, hi = month_block_boot(d, nb, seed)
    return float(d.mean()), lo, hi, len(d)
def select(f, rule="ra_sector", k=10, atr_cap=None):
    """rule in {score, score_sector, ra, ra_sector}."""
    g = f
    if atr_cap is not None: g = g[g.atr_pct14 <= atr_cap]
    if rule in ("ra","ra_sector"): g = g.assign(key=g.pred/g.atr_pct14.clip(lower=0.01))
    elif rule in ("score","score_sector"): g = g.assign(key=g.pred)
    else: raise ValueError(rule)
    g = g.sort_values(["fdate","key"], ascending=[True, False])
    if rule.endswith("sector"):
        g = g[~g.duplicated(["fdate","sector"])]
    return g.groupby("fdate", group_keys=False).head(k)
