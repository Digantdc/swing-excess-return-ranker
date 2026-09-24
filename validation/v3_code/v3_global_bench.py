#!/usr/bin/env python3
"""Lane V3 — independent per-market benchmark ladder for the global panel.

Anchors the champion's per-market IC: if the free one-line benchmarks are already strong in a market,
a high model IC there is a property of the market, not evidence about the model. Uses only columns
that live in data/dataset_global.parquet, with this lane's own IC / selection / bootstrap code.

Benchmarks (as SPEC §4.2 lists them): 1-month reversal (-r_21d), 12-1 momentum, residual 6-1
momentum, ATR%. r_21d is present only as the within-(market, date) rank f_r_21d; Spearman is
invariant to that monotone transform, so the IC is identical, and the selection rule is applied on
the rank (flagged where that matters).

Output: validation/v3_global_bench.json
"""
import json, os, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
DS = os.path.join(ROOT, "data", "dataset_global.parquet")
OUT = os.path.join(ROOT, "validation", "v3_global_bench.json")
ACCEPT = pd.Timestamp("2025-09-01")
OOS_FROM = pd.Timestamp("2019-01-01")


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def spearman(x, y):
    rx = pd.Series(x).rank().values
    ry = pd.Series(y).rank().values
    rx = rx - rx.mean()
    ry = ry - ry.mean()
    den = np.sqrt((rx * rx).sum() * (ry * ry).sum())
    return float((rx * ry).sum() / den) if den > 0 else np.nan


def month_block_boot(series, nb=400, seed=7):
    s = series.dropna()
    if len(s) < 10:
        return [float("nan"), float("nan")]
    per = pd.DatetimeIndex(s.index).to_period("M")
    blocks = [s.values[per == m] for m in per.unique()]
    rng = np.random.RandomState(seed)
    n = len(blocks)
    draws = np.array([np.concatenate([blocks[j] for j in rng.randint(0, n, n)]).mean() for _ in range(nb)])
    return [float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))]


def main():
    cols = ["fdate", "market", "sector", "y21", "r_o1_c21", "atr_pct14", "dv20_usd", "close_usd",
            "daily", "r_12_1", "resid_mom_6_1", "f_r_21d"]
    t = pq.read_table(DS, columns=cols)
    d = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    d["floored"] = np.where(d.market == "US", (d.dv20_usd >= 1e7) & (d.close_usd >= 5),
                            (d.dv20_usd >= 5e6) & (d.close_usd >= 1))
    f = d[d.floored & d.y21.notna() & (d.fdate >= OOS_FROM) & (d.fdate < ACCEPT) & (d.daily == 0)]
    f = f[["fdate", "market", "sector", "y21", "r_o1_c21", "atr_pct14", "r_12_1",
           "resid_mom_6_1", "f_r_21d"]].copy()
    del d
    log(f"OOS floored weekly rows {len(f):,}")

    BENCH = {"rev1m": (-f.f_r_21d, "1-month reversal (-r_21d, on its within-date rank)"),
             "mom121": (f.r_12_1, "12-1 momentum"),
             "resid_mom": (f.resid_mom_6_1, "residual 6-1 momentum"),
             "atr": (f.atr_pct14, "ATR% (the volatility benchmark)")}

    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"),
                    "window": "OOS weekly 2019-01 -> 2025-08, production floor",
                    "ic_cells": "per (market, fdate) with MORE THAN 30 names",
                    "independent_of": "code/wf_global.py"}, "benchmarks": {}}

    for name, (score, desc) in BENCH.items():
        g = f.assign(pred=score.values)
        g = g[g.pred.notna()]
        rows = []
        for (mk, fd), sub in g.groupby(["market", "fdate"], sort=False):
            if len(sub) >= 31:
                rows.append((mk, fd, spearman(sub.pred.values, sub.y21.values)))
        ic = pd.DataFrame(rows, columns=["market", "fdate", "ic"]).dropna()
        per = {}
        g = g.assign(ra=g.pred / g.atr_pct14.clip(lower=0.01))
        srt = g.sort_values(["market", "fdate", "ra"], ascending=[True, True, False], kind="mergesort")
        srt = srt.drop_duplicates(["market", "fdate", "sector"])
        top = srt[srt.groupby(["market", "fdate"]).cumcount() < 10]
        ex = top.groupby(["market", "fdate"]).y21.mean().reset_index().set_index("fdate")
        for mk, sub in ic.groupby("market"):
            if len(sub) < 5:
                per[mk] = {"status": "Not measurable"}
                continue
            s = sub.set_index("fdate").ic.sort_index()
            e = ex[ex.market == mk].y21.sort_index()
            per[mk] = {"ic_mean": round(float(s.mean()), 5), "ic_ci": [round(x, 5) for x in month_block_boot(s)],
                       "dates": int(len(s)),
                       "top10_ra_excess_pct": round(float(e.mean() * 100), 4),
                       "top10_ra_excess_ci_pct": [round(x * 100, 3) for x in month_block_boot(e)]}
        nonus = ic[ic.market != "US"].set_index("fdate").ic.sort_index()
        out["benchmarks"][name] = {"definition": desc, "per_market": dict(sorted(per.items())),
                                   "pooled_nonus_ic": float(nonus.mean()),
                                   "pooled_nonus_ic_ci": month_block_boot(nonus),
                                   "us_ic": float(ic[ic.market == "US"].ic.mean())}
        log(f"{name}: pooled non-US IC {out['benchmarks'][name]['pooled_nonus_ic']:+.4f} | "
            f"US {out['benchmarks'][name]['us_ic']:+.4f}")
        del g, ic, srt, top, ex

    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")


if __name__ == "__main__":
    main()
