#!/usr/bin/env python3
"""Lane V3 — V3-7: point-in-time / leakage audit of the global dataset.

For a random sample of (market, symbol, fdate) rows, recompute from the RAW dashboard panel:
  features  r_21d, atr_pct14, log_dv20        using bars <= fdate only
  label     r_o1_c21 = close[t+21]/open[t+1]  using bars >  fdate only
and compare with the stored values. Also verifies that y21 has ~zero mean within (market, fdate).

The date grid is rebuilt the way the builder does it (sparse-session filter on the market's own
close matrix), because the "21 bars" offsets are counted on that grid.

Output: validation/v3_pit.json
"""
import json, os, sys, time
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from pathlib import Path; ROOT = str(Path(__file__).resolve().parents[2])
TV = os.path.dirname(ROOT)
DASH = os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard")), "data")
OUT = os.environ.get("PIT_OUT", os.path.join(ROOT, "validation", "v3_pit.json"))
MARKETS = os.environ.get("PIT_MARKETS", "China,Japan,Germany,UK,India,Sweden,Canada").split(",")
PER_MARKET = int(os.environ.get("PIT_PER_MARKET", 6))
SEED = int(os.environ.get("PIT_SEED", 20260917))


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def market_grid(market):
    """Rebuild the builder's session grid for one market from the raw panel."""
    uni = pd.read_csv(os.path.join(DASH, "universe.csv"))
    u = uni[uni.region == market]
    u = u[~(u.sector.isin(["ETF"]) | u.lists.fillna("").str.contains("ETF", case=False))]
    syms = sorted(u.symbol.unique())
    px = pd.read_parquet(os.path.join(DASH, "ohlcv.parquet"), columns=["symbol", "date", "close"],
                         filters=[("symbol", "in", syms)])
    px = px.drop_duplicates(["symbol", "date"], keep="last")
    C = px.pivot(index="date", columns="symbol", values="close").astype("float32")
    C[C <= 0] = np.nan
    cnt = C.notna().sum(axis=1)
    med = cnt.rolling(21, center=True, min_periods=5).median()
    grid = C.index[(cnt >= 0.5 * med).values]
    del px, C
    return grid, syms


def bars_for(symbols, grid):
    px = pd.read_parquet(os.path.join(DASH, "ohlcv.parquet"),
                         columns=["symbol", "date", "open", "high", "low", "close", "volume"],
                         filters=[("symbol", "in", list(symbols))])
    px = px.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
    out = {}
    for s, g in px.groupby("symbol"):
        g = g.set_index("date").reindex(grid)
        for c in ("open", "high", "low", "close"):
            g.loc[g[c] <= 0, c] = np.nan
        out[s] = g
    return out


def recompute(g, t_pos):
    """g: one symbol's OHLCV on the market grid (DataFrame indexed by grid dates). t_pos = position of fdate."""
    C = g.close.values.astype("float64")
    O = g.open.values.astype("float64")
    H = g.high.values.astype("float64")
    L = g.low.values.astype("float64")
    V = g.volume.values.astype("float64")
    n = len(C)
    past = slice(0, t_pos + 1)                                   # bars <= fdate
    res = {}
    # r_21d
    res["r_21d"] = C[t_pos] / C[t_pos - 21] - 1 if t_pos >= 21 else np.nan
    # atr_pct14: Wilder EWM of true range, alpha = 1/14, adjust=False, min_periods=10
    prevC = np.concatenate([[np.nan], C[:-1]])
    tr = np.maximum(H - L, np.maximum(np.abs(H - prevC), np.abs(L - prevC)))
    atr = pd.Series(tr[past]).ewm(alpha=1 / 14, adjust=False, min_periods=10).mean().values
    res["atr_pct14"] = atr[-1] / C[t_pos]
    # log_dv20: log(clip(rolling 20 median of close*volume, 1))
    dv = pd.Series((C * V)[past]).rolling(20, min_periods=15).median().values
    res["log_dv20"] = float(np.log(max(dv[-1], 1.0))) if not np.isnan(dv[-1]) else np.nan
    # label from bars > fdate only
    res["r_o1_c21"] = (C[t_pos + 21] / O[t_pos + 1] - 1) if t_pos + 21 < n else np.nan
    res["entry_open"] = O[t_pos + 1] if t_pos + 1 < n else np.nan
    res["mae_21"] = (np.nanmin(L[t_pos + 1:t_pos + 22]) / O[t_pos + 1] - 1) if t_pos + 21 < n else np.nan
    return res


def main():
    rng = np.random.RandomState(SEED)

    # y21 within-(market, fdate) mean check on every non-US market/date (global dataset)
    t = pq.read_table(os.path.join(ROOT, "data", "dataset_global.parquet"),
                      columns=["fdate", "market", "symbol", "y21", "f_r_21d", "f_atr_pct14", "matured_21"])
    dg = t.to_pandas(self_destruct=True, split_blocks=True)
    del t
    gm = dg[dg.market != "US"].groupby(["market", "fdate"]).y21.mean()
    ymean = {"n_market_dates": int(len(gm)), "max_abs_mean": float(np.nanmax(np.abs(gm.values))),
             "p999_abs_mean": float(np.nanpercentile(np.abs(gm.values), 99.9)),
             "share_over_1e-6": float((np.abs(gm.values) > 1e-6).mean())}
    log(f"y21 within-(market,date) mean: max |mean| {ymean['max_abs_mean']:.3e}")

    checks = []
    rank_checks = []
    for mk in MARKETS:
        slug = mk.lower().replace(" ", "_")
        dm = pd.read_parquet(os.path.join(ROOT, "data", "mkt", f"dataset_{slug}.parquet"),
                             columns=["fdate", "symbol", "r_21d", "atr_pct14", "log_dv20",
                                      "r_o1_c21", "entry_open", "mae_21", "matured_21", "y21"])
        sub = dm[(dm.matured_21 == 1) & dm.r_o1_c21.notna()]
        if not len(sub):
            continue
        grid, _ = market_grid(mk)
        gpos = pd.Series(np.arange(len(grid)), index=grid)
        pick = sub.iloc[rng.choice(len(sub), PER_MARKET, replace=False)]
        bars = bars_for(pick.symbol.unique(), grid)
        for _, r in pick.iterrows():
            g = bars.get(r.symbol)
            if g is None or r.fdate not in gpos.index:
                checks.append({"market": mk, "symbol": r.symbol, "fdate": str(r.fdate.date()),
                               "error": "symbol or fdate not on the rebuilt grid"})
                continue
            got = recompute(g, int(gpos.loc[r.fdate]))
            row = {"market": mk, "symbol": r.symbol, "fdate": str(r.fdate.date())}
            for k in ("r_21d", "atr_pct14", "log_dv20", "r_o1_c21", "entry_open", "mae_21"):
                stored = float(r[k]) if pd.notna(r[k]) else None
                mine = None if (got[k] is None or (isinstance(got[k], float) and np.isnan(got[k]))) else float(got[k])
                row[k] = {"stored": stored, "recomputed": mine,
                          "abs_diff": None if (stored is None or mine is None) else abs(stored - mine),
                          "rel_diff": None if (stored is None or mine is None or abs(stored) < 1e-9)
                          else abs(stored - mine) / abs(stored)}
            checks.append(row)
        # rank-transform check: f_r_21d / f_atr_pct14 in dataset_global vs a re-rank of the raw
        d1 = dm.sample(n=min(len(dm), 400000), random_state=7)[["fdate", "symbol", "r_21d", "atr_pct14"]]
        j = dg[dg.market == mk][["fdate", "symbol", "f_r_21d", "f_atr_pct14"]].merge(
            dm[["fdate", "symbol", "r_21d", "atr_pct14"]], on=["fdate", "symbol"], how="inner")
        j["my_r"] = j.groupby("fdate").r_21d.rank(pct=True)
        j["my_a"] = j.groupby("fdate").atr_pct14.rank(pct=True)
        rank_checks.append({"market": mk, "rows": int(len(j)),
                            "max_abs_diff_f_r_21d": float(np.nanmax(np.abs(j.f_r_21d - j.my_r))),
                            "max_abs_diff_f_atr_pct14": float(np.nanmax(np.abs(j.f_atr_pct14 - j.my_a)))})
        del bars, grid, gpos, dm, j
        log(f"{mk}: {PER_MARKET} rows checked, ranks verified")

    fields = ("r_21d", "atr_pct14", "log_dv20", "r_o1_c21", "entry_open", "mae_21")
    summ = {}
    for k in fields:
        ds = [c[k]["abs_diff"] for c in checks if k in c and c[k]["abs_diff"] is not None]
        rs = [c[k]["rel_diff"] for c in checks if k in c and c[k]["rel_diff"] is not None]
        summ[k] = {"n": len(ds), "max_abs_diff": max(ds) if ds else None,
                   "max_rel_diff": max(rs) if rs else None,
                   "n_rel_gt_1e-3": int(sum(1 for x in rs if x > 1e-3))}
    out = {"meta": {"ts": time.strftime("%Y-%m-%d %H:%M"), "seed": SEED, "markets": MARKETS,
                    "rows_checked": len(checks),
                    "note": "raw feature/label values read from data/mkt/dataset_<market>.parquet; "
                            "dataset_global stores the RANKED copies (f_*), checked separately"},
           "y21_within_market_date_mean": ymean, "summary": summ,
           "rank_transform_check": rank_checks, "rows": checks}
    json.dump(out, open(OUT, "w"), indent=1, default=str)
    log(f"wrote {OUT}")
    for k, v in summ.items():
        log(f"  {k:12s} n={v['n']:2d} max|d|={v['max_abs_diff']} max rel={v['max_rel_diff']}")


if __name__ == "__main__":
    main()
