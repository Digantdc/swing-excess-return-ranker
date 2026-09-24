#!/usr/bin/env python3
"""Lane V3 — V3-5 (+ the V3-7 placebo): independent replication of the global champion's per-market
ranking and production-rule economics.

Definitions re-implemented from SPEC §4.2 and read (not imported) from code/wf_global.py:
  floored            US: dv20_usd >= 1e7 and close_usd >= 5;  else dv20_usd >= 5e6 and close_usd >= 1
  pooled OOS         predictions present, fdate < 2025-09-01, daily == 0
  per-market IC      Spearman(pred, y21) within (market, fdate), cells with MORE THAN 30 names
  production rule    ra = pred / max(atr_pct14, 0.01); sort desc within (market, fdate);
                     one name per sector; top 10
  CI                 month-block bootstrap of the mean, 400 draws, seed 7 (+ 4 extra seeds here)
  vs index           raw - idx_ret_21 (NOTE: price vs total-return conventions differ by market)

Usage: python3 validation/v3_code/v3_global_repl.py [config]
Output: validation/v3_global_repl.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
DS = os.path.join(ROOT, "data", "dataset_global.parquet")
PRED = os.path.join(ROOT, "validation", "global_preds")
OUT = os.path.join(ROOT, "validation", "v3_global_repl.json")
ACCEPT = pd.Timestamp("2025-09-01")
COST = 0.0025
H = 21
FOCUS = ["China", "Japan", "Germany", "UK", "India"]
NB = 400


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def spearman(x, y):
    rx = pd.Series(x).rank().values
    ry = pd.Series(y).rank().values
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
    return float((rx * ry).sum() / den) if den > 0 else np.nan


def per_cell_ic(f, min_n=31):
    """Spearman IC per (market, fdate) on cells with > 30 names. Own implementation."""
    rows = []
    for (mk, fd), g in f.groupby(["market", "fdate"], sort=False):
        if len(g) >= min_n:
            rows.append((mk, fd, spearman(g.pred.values, g.y.values)))
    ic = pd.DataFrame(rows, columns=["market", "fdate", "ic"]).dropna()
    return ic


def month_block_boot(series, nb=NB, seed=7):
    s = series.dropna()
    if len(s) < 10:
        return [float("nan"), float("nan")]
    per = pd.DatetimeIndex(s.index).to_period("M")
    blocks = [s.values[per == m] for m in per.unique()]
    rng = np.random.RandomState(seed)
    n = len(blocks)
    draws = np.empty(nb)
    for i in range(nb):
        pick = rng.randint(0, n, n)
        draws[i] = np.concatenate([blocks[j] for j in pick]).mean()
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def boot_seeds(series, seeds=(7, 101, 202, 303, 404)):
    return {str(s): month_block_boot(series, seed=s) for s in seeds}


def select_top(f, k=10):
    d = f.sort_values(["market", "fdate", "ra"], ascending=[True, True, False], kind="mergesort")
    d = d.drop_duplicates(["market", "fdate", "sector"])
    return d[d.groupby(["market", "fdate"]).cumcount() < k]


def market_metrics(sub, ic_m):
    """sub = one market's floored OOS rows with pred/y/raw/idx/atr/mae/sector."""
    sub = sub.assign(ra=sub.pred / sub.atr_pct14.clip(lower=0.01))
    top = select_top(sub, 10)
    top5 = select_top(sub, 5)
    out = {}
    for tag, t in (("top10_ra_sector", top), ("top5_ra_sector", top5)):
        t = t.assign(vs=t.raw - t.idx)
        p = t.groupby(["market", "fdate"]).agg(ex=("y", "mean"), med=("y", "median"),
                                               raw=("raw", "mean"), vs=("vs", "mean"),
                                               atr=("atr_pct14", "median"), n=("y", "size"))
        p = p.reset_index().set_index("fdate").sort_index()
        yrs = p.groupby(p.index.year).ex.mean()
        net = p.raw - COST
        out[tag] = {
            "dates": int(len(p)), "n_per_date": float(p.n.mean()),
            "excess_mean_pct": float(p.ex.mean() * 100),
            "excess_ci_pct": [x * 100 for x in month_block_boot(p.ex)],
            "excess_ci_seeds_pct": {k: [x * 100 for x in v] for k, v in boot_seeds(p.ex).items()},
            "excess_median_pct": float(p.med.median() * 100),
            "share_neg": float((t.y < 0).mean()),
            "p05_pct": float(t.y.quantile(0.05) * 100),
            "median_atr_pct": float(p.atr.median() * 100),
            "years_excess_pos": int((yrs > 0).sum()), "n_years": int(len(yrs)),
            "ic_by_year_of_excess": {str(k): round(float(v) * 100, 3) for k, v in yrs.items()},
            "vs_index_pct": float(p.vs.mean() * 100) if p.vs.notna().any() else None,
            "vs_index_ci_pct": [x * 100 for x in month_block_boot(p.vs)] if p.vs.notna().sum() > 10 else None,
            "raw_mean_pct": float(p.raw.mean() * 100),
            "book_ann_net_pct": float(net.mean() * 252 / H * 100),
        }
    s = ic_m.set_index("fdate").ic.sort_index()
    yic = s.groupby(s.index.year).mean()
    out["screen"] = {"ic_mean": float(s.mean()), "ic_ci": month_block_boot(s),
                     "ic_ci_seeds": boot_seeds(s),
                     "ic_std": float(s.std()), "icir": float(s.mean() / max(s.std(), 1e-9)),
                     "ic_pos_share": float((s > 0).mean()), "dates": int(len(s)),
                     "ic_by_year": {str(k): round(float(v), 4) for k, v in yic.items()},
                     "ic_years_pos": int((yic > 0).sum()), "n_years": int(len(yic))}
    out["names_per_date_median"] = float(sub.groupby("fdate").size().median())
    out["rows"] = int(len(sub))
    return out


def main():
    cfg = sys.argv[1] if len(sys.argv) > 1 else None
    ch_path = os.path.join(ROOT, "results", "global", "champion.json")
    override = {}
    if cfg is None:
        ch = json.load(open(ch_path))
        cfg = ch["champion"]
        override = ch.get("per_market_override", {}) or {}
    log(f"champion = {cfg}; overrides = {override}")

    cols = ["fdate", "market", "symbol", "sector", "y21", "r_o1_c21", "idx_ret_21", "mae_21",
            "atr_pct14", "dv20_usd", "close_usd", "daily"]
    t = pq.read_table(DS, columns=cols)
    d = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    d = d.rename(columns={"y21": "y", "r_o1_c21": "raw", "idx_ret_21": "idx", "mae_21": "mae"})
    d["floored"] = np.where(d.market == "US", (d.dv20_usd >= 1e7) & (d.close_usd >= 5),
                            (d.dv20_usd >= 5e6) & (d.close_usd >= 1))
    log(f"loaded {len(d):,} rows")

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "champion": cfg, "overrides": override,
                    "independent_of": "code/wf_global.py (not imported)",
                    "boot": "month-block, 400 draws, seeds 7/101/202/303/404"},
           "per_market": {}, "pooled": {}, "placebo": {}}

    preds = pd.read_parquet(os.path.join(PRED, f"{cfg}.parquet"))
    p = d.merge(preds, on=["fdate", "market", "symbol"], how="inner")
    del preds
    f = p[p.floored & p.y.notna() & (p.fdate < ACCEPT) & (p.daily == 0)].copy()
    log(f"pooled OOS floored rows {len(f):,}, markets {f.market.nunique()}")

    ic_all = per_cell_ic(f)
    log(f"IC cells {len(ic_all):,}")

    for mk in sorted(f.market.unique()):
        icm = ic_all[ic_all.market == mk]
        if len(icm) < 5:
            out["per_market"][mk] = {"status": "Not measurable",
                                     "reason": f"only {len(icm)} (market, date) cells have more than 30 eligible names",
                                     "names_per_date_median": float(f[f.market == mk].groupby("fdate").size().median()),
                                     "rows": int((f.market == mk).sum())}
            log(f"{mk}: NOT MEASURABLE ({len(icm)} IC cells)")
            continue
        out["per_market"][mk] = market_metrics(f[f.market == mk], icm)
        m = out["per_market"][mk]
        log(f"{mk}: IC {m['screen']['ic_mean']:+.4f} {np.round(m['screen']['ic_ci'],4)} | "
            f"top10 {m['top10_ra_sector']['excess_mean_pct']:+.2f}% "
            f"{np.round(m['top10_ra_sector']['excess_ci_pct'],2)} | names/date {m['names_per_date_median']:.0f}")

    nonus = ic_all[ic_all.market != "US"].set_index("fdate").ic.sort_index()
    out["pooled"] = {"ic_mean_nonus": float(nonus.mean()), "ic_ci_nonus": month_block_boot(nonus),
                     "ic_ci_nonus_seeds": boot_seeds(nonus),
                     "n_market_dates_nonus": int(len(nonus)),
                     "ic_mean_all": float(ic_all.ic.mean()),
                     "ic_by_market": {k: round(float(v), 4) for k, v in ic_all.groupby("market").ic.mean().items()}}
    log(f"pooled non-US IC {out['pooled']['ic_mean_nonus']:+.4f} {np.round(out['pooled']['ic_ci_nonus'],4)}")

    # --- V3-7 placebo: shuffle the label within (market, fdate); IC must collapse to ~0
    rng = np.random.RandomState(4242)
    g = f[["market", "fdate", "pred", "y"]].copy()
    g["y"] = g.groupby(["market", "fdate"], sort=False).y.transform(
        lambda s: s.values[rng.permutation(len(s))])
    icp = per_cell_ic(g)
    sp = icp.set_index("fdate").ic.sort_index()
    out["placebo"] = {"description": "labels permuted within (market, fdate); the ranking signal must vanish",
                      "ic_mean_all": float(icp.ic.mean()), "ic_ci": month_block_boot(sp),
                      "ic_mean_nonus": float(icp[icp.market != "US"].ic.mean()),
                      "cells": int(len(icp)),
                      "ic_by_market": {k: round(float(v), 5) for k, v in icp.groupby("market").ic.mean().items()},
                      "real_ic_mean_all": out["pooled"]["ic_mean_all"]}
    log(f"placebo IC {out['placebo']['ic_mean_all']:+.5f} (real {out['pooled']['ic_mean_all']:+.5f})")

    # --- acceptance window, scored once
    fa = p[p.floored & p.y.notna() & (p.fdate >= ACCEPT)].copy()
    if len(fa):
        ica = per_cell_ic(fa)
        acc = {}
        for mk in sorted(fa.market.unique()):
            icm = ica[ica.market == mk]
            if len(icm) < 5:
                acc[mk] = {"status": "Not measurable"}
                continue
            sub = fa[fa.market == mk].assign(ra=lambda x: x.pred / x.atr_pct14.clip(lower=0.01))
            top = select_top(sub, 10)
            pp = top.groupby(["market", "fdate"]).y.mean()
            acc[mk] = {"ic_mean": float(icm.ic.mean()), "dates": int(len(icm)),
                       "excess_mean_pct": float(pp.mean() * 100)}
        out["acceptance"] = acc

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
