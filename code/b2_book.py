"""LANE B2 — the owner's tranche book, sensitivity grid, scenarios, Monte Carlo.

usage:  python3 code/b2_book.py <config> [<config> ...]        # full run
        python3 code/b2_book.py <config> --quick               # primary cell only
"""
import os, sys, json, time
import numpy as np, pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_lib as L

ROOT = L.ROOT
RES = os.path.join(ROOT, "results")
NOT = L.NOTIONAL

# ------- the pre-registered primary cell (SPEC v0.2 §3) ----------------------
PRIMARY = dict(score="ra", atr_max=None, K=10, sector_cap=True, floor=1e7,
               hold=21, entry="open", stop="3atr", cost=0.0025)
FIXED_SELECTIONS = {                       # the four selections in wf_m022.selections()
    "top10_ra_sector": dict(score="ra", atr_max=None, K=10, sector_cap=True),
    "top10":           dict(score="pred", atr_max=None, K=10, sector_cap=False),
    "top10_atr5":      dict(score="pred", atr_max=0.05, K=10, sector_cap=False),
    "top5_ra_sector":  dict(score="ra", atr_max=None, K=5, sector_cap=True),
}
SCENARIOS = [("2016-17", "2016-07-07", "2017-12-31"), ("2018Q4", "2018-10-01", "2018-12-31"),
             ("covid_2020", "2020-02-01", "2020-06-30"), ("reflation_21_22", "2021-02-01", "2022-01-31"),
             ("bear_2022", "2022-01-01", "2022-12-31"), ("bull_23_24", "2023-01-01", "2024-12-31"),
             ("acceptance", "2025-09-01", "2026-12-31")]


# ---------------------------------------------------------------- book runner
class Book:
    def __init__(self, config):
        self.config = config
        self.syms, self.dates, self.O, self.Hm, self.Lo, self.C = L.panel_matrices()
        self.T = len(self.dates)
        self.spy = L.spy_daily(self.dates)
        self.d = L.load_universe(config)
        self.wk = self.d[self.d.daily == 0]
        acc = self.d[self.d.daily == 1]
        adates = np.sort(acc.fdate.unique())
        self.acc_weekly_dates = set(pd.DatetimeIndex(adates[::5]))
        self.acc = acc
        self._sel_cache, self._sim_cache, self._ew_cache = {}, {}, {}

    # ---- selection ---------------------------------------------------------
    def picks(self, score, atr_max, K, sector_cap, floor, cadence="weekly"):
        key = (score, atr_max, K, sector_cap, floor, cadence)
        if key in self._sel_cache:
            return self._sel_cache[key]
        if cadence == "weekly":
            src = pd.concat([self.wk, self.acc[self.acc.fdate.isin(self.acc_weekly_dates)]])
        elif cadence == "daily_acc":
            src = self.acc
        else:                                   # weekly 2016-2025 only
            src = self.wk
        p = L.select(src, score=score, atr_max=atr_max, K=K, sector_cap=sector_cap, floor_dv=floor)
        self._sel_cache[key] = p
        return p

    # ---- one cell ----------------------------------------------------------
    def cell(self, score="ra", atr_max=None, K=10, sector_cap=True, floor=1e7,
             hold=21, entry="open", stop="3atr", cost=0.0025, cadence="weekly",
             keep_paths=False):
        p = self.picks(score, atr_max, K, sector_cap, floor, cadence)
        gv = entry == "open_gapveto"
        emode = "close" if entry == "close" else "open"
        if gv:
            p = p[p.entry_gap < p.atr_pct14].reset_index(drop=True)
        skey = (score, atr_max, K, sector_cap, floor, cadence, hold, entry, stop)
        if skey in self._sim_cache:
            sim, g, c, v, npos = self._sim_cache[skey]
        else:
            sim = L.simulate(p, self.syms, self.dates, self.O, self.C,
                             H=hold, entry=emode, stop=stop)
            if sim is None:
                return None
            g, c, v, npos = L.daily_pnl(sim, self.T)
            if len(self._sim_cache) < 40:
                self._sim_cache[skey] = (sim, g, c, v, npos)
        spacing = 1.0 if cadence == "daily_acc" else 5.0
        capital = hold / spacing * K * NOT
        pnl = g - cost * c
        return self._metrics(sim, pnl, v, npos, capital, cost, hold, spacing, K,
                             cadence, keep_paths)

    def _window(self, npos, cadence):
        live = np.where(npos > 0)[0]
        lo, hi = live[0], live[-1]
        if cadence != "daily_acc":
            lo = max(lo, int(np.searchsorted(self.dates, L.SPY_START)))
        return lo, hi

    def _metrics(self, sim, pnl, val, npos, capital, cost, hold, spacing, K,
                 cadence, keep_paths):
        lo, hi = self._window(npos, cadence)
        sl = slice(lo, hi + 1)
        dts = self.dates[sl]
        r = pnl[sl] / capital
        rs = np.nan_to_num(self.spy[sl])
        m = L.perf(r, dts, "book")
        m.update(exposure=float(val[sl].mean() / capital),
                 avg_positions=float(npos[sl].mean()), capital=float(capital),
                 window=[str(dts[0].date()), str(dts[-1].date())])
        # trade level ------------------------------------------------------
        pk = sim["picks"]
        tr_ret = sim["exit_px"] / sim["fill"] - 1.0 - cost
        tr_pnl = sim["gross_pnl"] - cost * (0.5 * sim["notional_in"] + 0.5 * sim["notional_out"])
        ok = sim["shares"] > 0
        tr_ret, tr_pnl = tr_ret[ok], tr_pnl[ok]
        ent_dt = self.dates[np.minimum(sim["t0"][ok], self.T - 1)]
        inw = (ent_dt >= dts[0]) & (ent_dt <= dts[-1])
        tr_ret, tr_pnl, ent_dt = tr_ret[inw], tr_pnl[inw], ent_dt[inw]
        gains, losses = tr_pnl[tr_pnl > 0].sum(), -tr_pnl[tr_pnl < 0].sum()
        yrs = len(r) / 252.0
        m.update(n_trades=int(len(tr_ret)), trades_per_year=float(len(tr_ret) / yrs),
                 win_rate=float((tr_ret > 0).mean()),
                 mean_trade_pct=float(tr_ret.mean() * 100),
                 median_trade_pct=float(np.median(tr_ret) * 100),
                 p05_trade_pct=float(np.percentile(tr_ret, 5) * 100),
                 p95_trade_pct=float(np.percentile(tr_ret, 95) * 100),
                 profit_factor=float(gains / losses) if losses > 0 else None,
                 stop_hit_rate=float(sim["stopped"][ok][inw].mean()),
                 mean_hold_days=float(sim["hold_days"][ok][inw].mean()),
                 turnover_ann=float(len(tr_ret) / yrs * NOT * 2 / capital))
        m["vs_spy_ann_pp"] = m["ann_return_pct"] - float(rs.mean() * 252 * 100)
        if keep_paths:
            m["_r"] = r; m["_rs"] = rs; m["_dts"] = dts
            m["_tr_ret"] = tr_ret; m["_tr_dt"] = ent_dt; m["_tr_pnl"] = tr_pnl
            m["_sim"] = sim; m["_inw"] = inw; m["_ok"] = ok
        return m

    # ---- equal-weight universe held as the SAME tranche book ---------------
    def ew_tranche(self, floor=1e7, hold=21, entry="open", cost=0.0025, cadence="weekly",
                   chunk=200_000):
        """The floored universe bought equal-$ under the owner's own rules (no stop),
        each tranche sharing the same $-per-tranche as the 10-name book. This is the
        apples-to-apples 'equal-weight universe' benchmark for the book."""
        if cadence == "weekly":
            src = pd.concat([self.wk, self.acc[self.acc.fdate.isin(self.acc_weekly_dates)]])
        else:
            src = self.acc
        f = src[(src.dv20 >= floor) & (src.close0 >= L.MIN_PX)].reset_index(drop=True)
        n_per = f.groupby("fdate").symbol.transform("size").values
        g = np.zeros(self.T); c = np.zeros(self.T); v = np.zeros(self.T); npos = np.zeros(self.T)
        for a in range(0, len(f), chunk):
            sub = f.iloc[a:a + chunk].reset_index(drop=True)
            w = 10.0 * NOT / n_per[a:a + chunk]          # same $ per tranche as K=10 x $8k
            sim = L.simulate(sub.assign(_w=w), self.syms, self.dates, self.O, self.C,
                             H=hold, entry=entry, stop="none", notional=1.0)
            if sim is None:
                continue
            sim["shares"] = sim["picks"]._w.values / sim["fill"]   # fractional, equal-$
            gg, cc, vv, nn = L.daily_pnl(sim, self.T)
            g += gg; c += cc; v += vv; npos += nn
        capital = hold / (1.0 if cadence == "daily_acc" else 5.0) * 10 * NOT
        lo, hi = self._window(npos, cadence)
        sl = slice(lo, hi + 1)
        r = (g - cost * c)[sl] / capital
        m = L.perf(r, self.dates[sl], "EW universe (owner's rules, equal-$, no stop)")
        m["exposure"] = float(v[sl].mean() / capital)
        m["avg_names"] = float(npos[sl].mean())
        return m, r, lo, hi

    # ---- equal-weight universe --------------------------------------------
    def ew_index(self, floor=1e7):
        if floor in self._ew_cache:
            return self._ew_cache[floor]
        src = pd.concat([self.wk, self.acc])
        f = src[(src.dv20 >= floor) & (src.close0 >= L.MIN_PX)]
        sidx = pd.Series(np.arange(len(self.syms)), index=self.syms)
        tidx = pd.Series(np.arange(self.T), index=self.dates)
        M = np.zeros((len(self.syms), self.T), bool)
        si = sidx.reindex(f.symbol).values
        ti = tidx.reindex(f.fdate).values
        good = np.isfinite(si.astype("float64")) & np.isfinite(ti.astype("float64"))
        M[si[good].astype(int), ti[good].astype(int)] = True
        # carry membership forward between formation dates
        col_has = M.any(0)
        idx = np.maximum.accumulate(np.where(col_has, np.arange(self.T), -1))
        idx = np.where(idx < 0, 0, idx)
        M = M[:, idx]
        R = np.zeros((len(self.syms), self.T), "float32")
        R[:, 1:] = self.C[:, 1:] / self.C[:, :-1] - 1.0
        good = M & np.isfinite(R) & (np.abs(R) < 0.5)
        cnt = good.sum(0)
        ew = np.where(cnt > 0, np.where(good, R, 0).sum(0) / np.maximum(cnt, 1), 0.0)
        self._ew_cache[floor] = ew
        return ew


# ---------------------------------------------------------------- reporting
def bench_stats(r, dts, label):
    return L.perf(np.nan_to_num(r), dts, label)


def bootstrap_block(prim, seed=7):
    r, dts = prim["_r"], prim["_dts"]
    out = {}
    out["ann_return_ci_pct"] = L.boot_month(r, dts, lambda x: x.mean() * 252 * 100, 500, seed)
    out["sharpe_ci"] = L.boot_month(r, dts, lambda x: x.mean() / max(x.std(ddof=1), 1e-12) * np.sqrt(252), 500, seed)
    ex = r - prim["_rs"]
    out["vs_spy_ann_ci_pp"] = L.boot_month(ex, dts, lambda x: x.mean() * 252 * 100, 500, seed)
    tr, tdt = prim["_tr_ret"], prim["_tr_dt"]
    out["mean_trade_ci_pct"] = L.boot_month(tr, tdt, lambda x: x.mean() * 100, 500, seed)
    return out


def yearly(prim, ew, spy_r):
    r, dts, rs = prim["_r"], prim["_dts"], prim["_rs"]
    df = pd.DataFrame({"y": dts.year, "book": r, "spy": rs, "ew": ew})
    tr = pd.DataFrame({"y": pd.DatetimeIndex(prim["_tr_dt"]).year, "ret": prim["_tr_ret"],
                       "pnl": prim["_tr_pnl"]})
    tg = tr.groupby("y")
    tstat = {int(y): {"n": int(len(s)), "win": float((s.ret > 0).mean()),
                      "mean": float(s.ret.mean() * 100), "med": float(s.ret.median() * 100),
                      "pf": float(s.pnl[s.pnl > 0].sum() / max(-s.pnl[s.pnl < 0].sum(), 1e-9))}
             for y, s in tg}
    g = df.groupby("y")
    rows = []
    for y, sub in g:
        rows.append({"year": int(y), "days": int(len(sub)),
                     "book_pct": float(sub.book.sum() * 100),
                     "book_compound_pct": float((np.prod(1 + sub.book.values) - 1) * 100),
                     "spy_pct": float((np.prod(1 + sub.spy.values) - 1) * 100),
                     "ew_pct": float((np.prod(1 + sub.ew.values) - 1) * 100),
                     "book_sharpe": float(sub.book.mean() / max(sub.book.std(ddof=1), 1e-12) * np.sqrt(252)),
                     "book_max_dd_pct": float(L.dd_curve(sub.book.values) * 100)})
        rows[-1]["vs_spy_pp"] = rows[-1]["book_compound_pct"] - rows[-1]["spy_pct"]
        rows[-1].update({("trade_" + k): v for k, v in tstat.get(int(y), {}).items()})
    return rows


def scenarios(prim, ew):
    r, dts, rs = prim["_r"], prim["_dts"], prim["_rs"]
    out = []
    for name, a, b in SCENARIOS:
        m = (dts >= pd.Timestamp(a)) & (dts <= pd.Timestamp(b))
        if m.sum() < 10:
            continue
        out.append({"scenario": name, "from": str(dts[m][0].date()), "to": str(dts[m][-1].date()),
                    "days": int(m.sum()),
                    "book_pct": float((np.prod(1 + r[m]) - 1) * 100),
                    "spy_pct": float((np.prod(1 + rs[m]) - 1) * 100),
                    "ew_pct": float((np.prod(1 + ew[m]) - 1) * 100),
                    "book_max_dd_pct": float(L.dd_curve(r[m]) * 100),
                    "spy_max_dd_pct": float(L.dd_curve(rs[m]) * 100)})
        out[-1]["vs_spy_pp"] = out[-1]["book_pct"] - out[-1]["spy_pct"]
    # worst 10 SPY sessions and the 10 sessions after each
    w = np.argsort(rs)[:10]
    after = []
    for i in sorted(w):
        j = slice(i + 1, min(i + 11, len(rs)))
        after.append({"date": str(dts[i].date()), "spy_day_pct": float(rs[i] * 100),
                      "book_day_pct": float(r[i] * 100),
                      "book_next10_pct": float((np.prod(1 + r[j]) - 1) * 100),
                      "spy_next10_pct": float((np.prod(1 + rs[j]) - 1) * 100)})
    return out, after


def monte_carlo(prim, ew, n=1000, seed=11):
    r, dts, rs = prim["_r"], prim["_dts"], prim["_rs"]
    blocks = L.month_blocks(dts)
    rng = np.random.default_rng(seed)
    B = len(blocks)
    bk = np.empty(n); sp = np.empty(n)
    for i in range(n):
        picks, tot = [], 0
        while tot < 252:
            j = rng.integers(0, B)
            picks.append(blocks[j]); tot += len(blocks[j])
        idx = np.concatenate(picks)[:252]
        bk[i] = np.prod(1 + r[idx]) - 1
        sp[i] = np.prod(1 + rs[idx]) - 1
    tr, tdt = prim["_tr_ret"], prim["_tr_dt"]
    per_yr = prim["trades_per_year"]; cap = prim["capital"]
    rng2 = np.random.default_rng(seed + 1)
    tb = np.empty(n)
    ntr = int(round(per_yr))
    for i in range(n):
        s = rng2.integers(0, len(tr), ntr)
        tb[i] = (prim["_tr_pnl"][s].sum()) / cap
    def q(a):
        return {"median_pct": float(np.median(a) * 100), "p05_pct": float(np.percentile(a, 5) * 100),
                "p25_pct": float(np.percentile(a, 25) * 100), "p75_pct": float(np.percentile(a, 75) * 100),
                "p95_pct": float(np.percentile(a, 95) * 100),
                "p_lt_0": float((a < 0).mean()), "p_lt_m10": float((a < -0.10).mean())}
    return {"draws": n, "month_block_12m_book": q(bk), "month_block_12m_spy": q(sp),
            "p_book_gt_spy": float((bk > sp).mean()),
            "trade_bootstrap_12m": q(tb), "trades_resampled": ntr}


def capacity(prim):
    pk = prim["_sim"]["picks"]
    dv = pk.dv20_med.values.astype("float64")
    dv = np.where(np.isfinite(dv) & (dv > 0), dv, pk.dv20.values)
    share = float((NOT > 0.001 * dv).mean())
    return {"share_notional_gt_0.1pct_mdv": share,
            "median_mdv_usd": float(np.median(dv)),
            "p05_mdv_usd": float(np.percentile(dv, 5)),
            "median_notional_bps_of_mdv": float(np.median(NOT / dv) * 1e4),
            "p95_notional_bps_of_mdv": float(np.percentile(NOT / dv, 95) * 1e4)}


def deflated(prim, extra_trials=0):
    led = os.path.join(RES, "trial_ledger.jsonl")
    n_trials = sum(1 for _ in open(led)) if os.path.exists(led) else 11
    try:
        wf = json.load(open(os.path.join(RES, "walkforward_m022.json")))
        srs = [v["pooled"]["sel"]["top10_ra_sector"].get("book_sharpe_tranche")
               for v in wf.values() if isinstance(v, dict) and "pooled" in v]
        srs = [s for s in srs if s is not None]
        sd = float(np.std(srs, ddof=1)) if len(srs) > 2 else 0.5
    except Exception:
        sd = 0.5
    return {"ledger_trials": int(n_trials),
            "primary": L.deflated_sharpe(prim["sharpe"], prim["n_days"], prim["skew"],
                                         prim["kurt"], n_trials, sd),
            "with_grid_trials": L.deflated_sharpe(prim["sharpe"], prim["n_days"], prim["skew"],
                                                  prim["kurt"], n_trials + extra_trials, sd)}


# ---------------------------------------------------------------- grid
GRID = dict(score=["ra", "pred"], atr_max=[None, 0.05], K=[5, 10, 20],
            sector_cap=[True, False], floor=[1e7, 5e7], hold=[10, 21, 42],
            entry=["open", "close", "open_gapveto"], stop=["none", "2atr", "3atr", "trail3atr"],
            cost=[0.0010, 0.0025, 0.0050])


def run_grid(bk, ci_lo, ci_hi, primary_ann):
    rows = []
    t0 = time.time()
    for floor in GRID["floor"]:
        for score in GRID["score"]:
            for atr_max in GRID["atr_max"]:
                for K in GRID["K"]:
                    for sc in GRID["sector_cap"]:
                        bk._sim_cache.clear()
                        for hold in GRID["hold"]:
                            for entry in GRID["entry"]:
                                for stop in GRID["stop"]:
                                    for cost in GRID["cost"]:
                                        try:
                                            m = bk.cell(score=score, atr_max=atr_max, K=K,
                                                        sector_cap=sc, floor=floor, hold=hold,
                                                        entry=entry, stop=stop, cost=cost)
                                        except Exception:
                                            m = None
                                        if m is None:
                                            continue
                                        rows.append({"score": score, "atr_max": atr_max, "K": K,
                                                     "sector_cap": sc, "floor": floor, "hold": hold,
                                                     "entry": entry, "stop": stop, "cost": cost,
                                                     "ann_pct": round(m["ann_return_pct"], 3),
                                                     "cagr_pct": round(m["cagr_pct"], 3),
                                                     "sharpe": round(m["sharpe"] or 0, 3),
                                                     "max_dd_pct": round(m["max_dd_pct"], 2),
                                                     "vs_spy_pp": round(m["vs_spy_ann_pp"], 3),
                                                     "win": round(m["win_rate"], 4),
                                                     "mean_trade_pct": round(m["mean_trade_pct"], 4),
                                                     "trades_yr": round(m["trades_per_year"], 1),
                                                     "pf": round(m["profit_factor"] or 0, 3),
                                                     "exposure": round(m["exposure"], 3),
                                                     "ret_dd": round(m["ann_return_pct"] / max(abs(m["max_dd_pct"]), 1e-6), 3)})
        L.log(f"  grid floor={floor:.0e} done: {len(rows)} cells ({time.time()-t0:.0f}s)")
    g = pd.DataFrame(rows)
    g["noise"] = (g.ann_pct >= ci_lo) & (g.ann_pct <= ci_hi)
    return g


def marginals(g, prim_key):
    """One-at-a-time moves away from the primary cell."""
    out = []
    base = g
    for k, v in prim_key.items():
        base = base[base[k] == v] if v is not None else base[base[k].isna()]
    if len(base) == 0:
        return out
    b = base.iloc[0]
    for k in ["score", "atr_max", "K", "sector_cap", "floor", "hold", "entry", "stop", "cost"]:
        for v in GRID[k]:
            if (v is None and prim_key[k] is None) or v == prim_key[k]:
                continue
            q = g.copy()
            for k2, v2 in prim_key.items():
                if k2 == k:
                    continue
                q = q[q[k2] == v2] if v2 is not None else q[q[k2].isna()]
            q = q[q[k].isna()] if v is None else q[q[k] == v]
            if len(q) == 0:
                continue
            row = q.iloc[0]
            out.append({"knob": k, "from": str(prim_key[k]), "to": str(v),
                        "ann_pct": float(row.ann_pct), "d_ann_pp": float(row.ann_pct - b.ann_pct),
                        "sharpe": float(row.sharpe), "d_sharpe": float(row.sharpe - b.sharpe),
                        "max_dd_pct": float(row.max_dd_pct), "vs_spy_pp": float(row.vs_spy_pp),
                        "mean_trade_pct": float(row.mean_trade_pct),
                        "ret_dd": float(row.ret_dd), "d_ret_dd": float(row.ret_dd - b.ret_dd),
                        "d_max_dd_pp": float(row.max_dd_pct - b.max_dd_pct),
                        "inside_primary_ci": bool(row.noise)})
    return out


# ---------------------------------------------------------------- driver
def run_config(config, do_grid=True):
    t0 = time.time()
    L.log(f"=== B2 book: {config} ===")
    bk = Book(config)
    prim = bk.cell(**PRIMARY, keep_paths=True)
    ew_full = bk.ew_index(PRIMARY["floor"])
    lo = int(np.searchsorted(bk.dates, prim["_dts"][0]))
    hi = lo + len(prim["_dts"])
    ew = ew_full[lo:hi]
    L.log(f"  primary: ann {prim['ann_return_pct']:+.2f}% sharpe {prim['sharpe']:.2f} "
          f"dd {prim['max_dd_pct']:.1f}% vsSPY {prim['vs_spy_ann_pp']:+.2f}pp "
          f"trades/yr {prim['trades_per_year']:.0f} ({time.time()-t0:.0f}s)")

    res = {"config": config, "generated": time.strftime("%Y-%m-%d %H:%M"),
           "book_rules": {"notional_per_position": NOT, "whole_shares": True,
                          "entry": "next session open", "hold_sessions": PRIMARY["hold"],
                          "exit": "horizon close", "stop": "close < entry - 3*ATR14 -> next open",
                          "cost_round_trip": PRIMARY["cost"], "cadence": "weekly tranches",
                          "capital_base_usd": prim["capital"],
                          "capital_formula": "hold/spacing * K * $8,000 = 21/5 * 10 * 8000",
                          "selection": "top-10 by pred/ATR14%, one per sector, >=$10M/day, close >=$5",
                          "window_note": "book starts 2016-07-07 (first SPY daily bar available)"},
           "primary": {k: v for k, v in prim.items() if not k.startswith("_")}}
    res["benchmarks"] = {"spy_buy_hold": bench_stats(prim["_rs"], prim["_dts"], "SPY"),
                         "ew_universe": bench_stats(ew, prim["_dts"], "EW universe (daily-rebal, floored)")}
    try:
        ewb, ewr, elo, ehi = bk.ew_tranche(floor=PRIMARY["floor"], hold=PRIMARY["hold"],
                                           entry="open", cost=PRIMARY["cost"])
        res["benchmarks"]["ew_tranche_book"] = ewb
        ewr_al = np.zeros(len(prim["_dts"]))
        n = min(len(ewr), len(ewr_al)); ewr_al[:n] = ewr[:n]
        res["benchmarks"]["ew_tranche_book"]["vs_book_ann_pp"] = float(
            prim["ann_return_pct"] - ewb["ann_return_pct"])
        res["bootstrap_vs_ew"] = {"vs_ew_tranche_ann_ci_pp": L.boot_month(
            prim["_r"] - ewr_al, prim["_dts"], lambda x: x.mean() * 252 * 100, 500, 7)}
    except Exception as e:
        L.log(f"  ew_tranche failed: {e}")
    res["bootstrap"] = bootstrap_block(prim)
    res["yearly"] = yearly(prim, ew, prim["_rs"])
    res["nw_alpha"] = L.newey_west_alpha(prim["_r"], prim["_rs"], lags=21)
    sc, worst = scenarios(prim, ew)
    res["scenarios"] = sc; res["worst_spy_sessions"] = worst
    res["monte_carlo"] = monte_carlo(prim, ew)
    res["capacity"] = capacity(prim)

    # the four pre-registered selections, primary settings otherwise
    res["fixed_selections"] = {}
    for name, s in FIXED_SELECTIONS.items():
        m = bk.cell(**{**PRIMARY, **s})
        res["fixed_selections"][name] = {k: v for k, v in m.items() if not k.startswith("_")}

    # acceptance window: weekly vs daily entries
    res["acceptance"] = {}
    try:
        m = bk.cell(**PRIMARY, cadence="daily_acc")
        res["acceptance"]["daily_entries"] = {k: v for k, v in m.items() if not k.startswith("_")}
    except Exception as e:
        res["acceptance"]["daily_entries"] = {"error": str(e)}
    res["acceptance"]["weekly_entries_slice"] = next(
        (x for x in sc if x["scenario"] == "acceptance"), None)

    if do_grid:
        ci = res["bootstrap"]["ann_return_ci_pct"]
        g = run_grid(bk, ci[0], ci[1], prim["ann_return_pct"])
        g.to_csv(os.path.join(RES, f"b2_grid_{config}.csv"), index=False)
        pk = {k: PRIMARY[k] for k in ["score", "atr_max", "K", "sector_cap", "floor",
                                      "hold", "entry", "stop", "cost"]}
        gs = g.sort_values("ann_pct", ascending=False)
        res["grid"] = {"n_cells": int(len(g)),
                       "primary_cell": pk,
                       "best10": gs.head(10).to_dict("records"),
                       "worst10": gs.tail(10).to_dict("records"),
                       "share_beating_spy": float((g.vs_spy_pp > 0).mean()),
                       "share_inside_primary_ci": float(g.noise.mean()),
                       "median_ann_pct": float(g.ann_pct.median()),
                       "marginals": marginals(g, pk)}
        res["deflated_sharpe"] = deflated(prim, extra_trials=len(g))
    else:
        res["deflated_sharpe"] = deflated(prim, 0)

    pd.DataFrame({"date": prim["_dts"], "r_book": prim["_r"], "r_spy": prim["_rs"],
                  "r_ew": ew}).to_parquet(os.path.join(RES, f"b2_daily_{config}.parquet"), index=False)
    out = os.path.join(RES, f"backtest_m022_{config}.json")
    json.dump(res, open(out, "w"), indent=1, default=str)
    L.log(f"  wrote {out} ({time.time()-t0:.0f}s)")
    return res


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    quick = "--quick" in sys.argv
    for c in args:
        try:
            run_config(c, do_grid=not quick)
        except Exception as e:
            import traceback
            L.log(f"FAILED {c}: {e}\n{traceback.format_exc()[-2000:]}")
