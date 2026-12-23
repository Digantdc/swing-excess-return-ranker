"""LANE B2 — shared engine for the owner's tranche book (M-022).

Builds the exact book the owner described:
  formation date f -> pre-registered selection -> enter at the NEXT session's open
  -> $8,000 per position (whole shares) -> hold H sessions (exit at the horizon close)
  -> disaster stop: exit at the next OPEN after a close below entry - m*ATR14(dollars)
  -> cost c (round trip, split half on each leg) -> daily mark-to-market from raw bars.

Everything is vectorised over positions; no per-trade python loops.
"""
import os, json, warnings
import numpy as np, pandas as pd

warnings.filterwarnings("ignore")
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(v, "2")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TV = os.path.dirname(ROOT)
DS = os.path.join(ROOT, "data", "dataset_m022.parquet")
PANEL = os.path.join(ROOT, "data", "panel.parquet")
PRED_DIR = os.path.join(ROOT, "validation", "wf_preds")
COCKPIT = os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard"))   # TradingView-built panels (sibling checkout by default)
BENCH = os.path.join(COCKPIT, "data", "benchmarks.parquet")
CACHE = os.path.join(ROOT, "state", "b2_cache")
os.makedirs(CACHE, exist_ok=True)

NOTIONAL = 8000.0          # $ per position, whole shares
COST = 0.0025              # round trip
FLOOR_DV = 1e7             # $10M/day
MIN_PX = 5.0
START = "2016-01-01"       # OOS starts here; SPY daily history starts 2016-07-06
SPY_START = pd.Timestamp("2016-07-07")   # first session with a computable SPY daily return


def log(msg, fn="b2.log"):
    line = f"[{pd.Timestamp.now():%H:%M:%S}] {msg}"
    print(line, flush=True)
    with open(os.path.join(ROOT, "state", fn), "a") as f:
        f.write(line + "\n")


# ---------------------------------------------------------------- raw bars
def panel_matrices():
    """Wide float32 matrices O/H/L/C indexed [symbol, session] from 2015-01 on."""
    cache = os.path.join(CACHE, "panel_mat.npz")
    # A cache older than the panel mixes two split-adjustment bases: SNDK's 10-for-1 (2026-12-01) made three trades read 12x on 2026-12-23.
    if os.path.exists(cache) and os.path.getmtime(cache) > os.path.getmtime(PANEL):
        z = np.load(cache, allow_pickle=True)
        return (list(z["syms"]), pd.DatetimeIndex(z["dates"]),
                z["O"], z["H"], z["L"], z["C"])
    p = pd.read_parquet(PANEL, columns=["symbol", "date", "open", "high", "low", "close"])
    p = p[p.date >= pd.Timestamp("2015-01-01")]
    dates = pd.DatetimeIndex(np.sort(p.date.unique()))
    syms = np.sort(p.symbol.unique())
    si = pd.Series(np.arange(len(syms)), index=syms)
    ti = pd.Series(np.arange(len(dates)), index=dates)
    r = si.reindex(p.symbol).values
    c = ti.reindex(p.date).values
    out = []
    for col in ("open", "high", "low", "close"):
        m = np.full((len(syms), len(dates)), np.nan, "float32")
        m[r, c] = p[col].values
        out.append(m)
    np.savez_compressed(cache, syms=syms, dates=dates.values,
                        O=out[0], H=out[1], L=out[2], C=out[3])
    return (list(syms), dates, *out)


def spy_daily(dates):
    b = pd.read_parquet(BENCH, columns=["symbol", "date", "close"])
    s = b[b.symbol == "SPY"].set_index("date").close.reindex(dates)
    return (s / s.shift(1) - 1).values.astype("float64")


# ---------------------------------------------------------------- universe
def load_universe(config):
    """Dataset rows joined to this config's OOS predictions, floored later."""
    cols = ["fdate", "symbol", "sector", "daily", "log_dv20", "log_price",
            "entry_open", "entry_gap", "atr_pct14", "dv20_med", "beta_63"]
    d = pd.read_parquet(DS, columns=cols)
    d = d[d.fdate >= pd.Timestamp(START)]
    pr = pd.read_parquet(os.path.join(PRED_DIR, f"{config}.parquet"))
    d = d.merge(pr, on=["fdate", "symbol"], how="inner")
    d = d[d.pred.notna() & d.atr_pct14.notna() & d.entry_open.notna() & (d.entry_open > 0)]
    d["close0"] = np.exp(d.log_price.astype("float64"))
    d["dv20"] = np.exp(d.log_dv20.astype("float64"))
    return d.reset_index(drop=True)


def select(d, score="ra", atr_max=None, K=10, sector_cap=True, floor_dv=FLOOR_DV,
           min_px=MIN_PX, gap_veto=False):
    """Pre-registered selection rule. score: 'pred' or 'ra' (= pred / ATR14%)."""
    f = d[(d.dv20 >= floor_dv) & (d.close0 >= min_px)]
    if atr_max is not None:
        f = f[f.atr_pct14 <= atr_max]
    if gap_veto:
        f = f[f.entry_gap.abs() < f.atr_pct14]
    s = f.pred.values if score == "pred" else (f.pred.values / np.maximum(f.atr_pct14.values, 0.01))
    f = f.assign(_s=s).sort_values(["fdate", "_s"], ascending=[True, False])
    if sector_cap:
        f = f[~f.duplicated(["fdate", "sector"])]
    return f.groupby("fdate", sort=False).head(K).reset_index(drop=True)


# ---------------------------------------------------------------- simulation
def simulate(picks, syms, dates, O, C, H=21, entry="open", stop="3atr",
             notional=NOTIONAL, max_win=None):
    """Vectorised path simulation. Returns a dict of per-position arrays.

    entry: 'open'  -> fill at the open of session f+1, exit at the close of f+H
           'close' -> fill at the signal close (session f), exit at the close of f+H
    stop:  'none' | '2atr' | '3atr' | 'trail3atr'
           trigger = a CLOSE below the level; exit at the NEXT session's open.
    """
    sidx = pd.Series(np.arange(len(syms)), index=syms)
    tidx = pd.Series(np.arange(len(dates)), index=dates)
    si = sidx.reindex(picks.symbol).values
    fi = tidx.reindex(picks.fdate).values
    ok = np.isfinite(si.astype("float64")) & np.isfinite(fi.astype("float64"))
    picks = picks[ok].reset_index(drop=True)
    si = si[ok].astype(np.int64); fi = fi[ok].astype(np.int64)

    T = C.shape[1]
    if entry == "open":
        t0 = fi + 1                     # fill session
        e = H - 1                       # exit offset from t0 (close of f+H)
        scan_from = 0                   # the entry day's own close can trigger
    else:
        t0 = fi                         # fill at the signal close
        e = H
        scan_from = 1
    W = e + 2                           # +1 for the next-open exit, +1 inclusive
    keep = (t0 >= 0) & (t0 + e < T)
    picks = picks[keep].reset_index(drop=True); si = si[keep]; t0 = t0[keep]; fi = fi[keep]
    n = len(si)
    if n == 0:
        return None

    cols = np.minimum(t0[:, None] + np.arange(W)[None, :], T - 1)
    Cw = C[si[:, None], cols].astype("float64")
    Ow = O[si[:, None], cols].astype("float64")

    # forward-fill inside the window so a halt/delist does not create NaN P&L
    valid = np.isfinite(Cw)
    last_valid = np.where(valid.any(1), W - 1 - np.argmax(valid[:, ::-1], 1), 0)
    ff = np.maximum.accumulate(np.where(valid, np.arange(W)[None, :], 0), axis=1)
    Cw = np.take_along_axis(Cw, ff, 1)
    Ow = np.where(np.isfinite(Ow), Ow, Cw)

    fill = picks.entry_open.values.astype("float64") if entry == "open" else picks.close0.values
    bad = ~np.isfinite(fill) | (fill <= 0)
    fill = np.where(bad, Cw[:, 0], fill)
    shares = np.floor(notional / fill)
    live = shares > 0

    atr_d = picks.atr_pct14.values.astype("float64") * picks.close0.values   # ATR in $
    mult = {"none": None, "2atr": 2.0, "3atr": 3.0, "trail3atr": 3.0}[stop]
    exit_off = np.full(n, e, np.int64)
    stopped = np.zeros(n, bool)
    if mult is not None:
        if stop == "trail3atr":
            ref = np.maximum.accumulate(np.concatenate([fill[:, None], Cw[:, 1:]], 1), axis=1)
        else:
            ref = np.repeat(fill[:, None], W, 1)
        lvl = ref - mult * atr_d[:, None]
        trig = Cw < lvl
        trig[:, :scan_from] = False
        if e < W:
            trig[:, e:] = False          # only closes strictly before the exit close
        any_t = trig.any(1)
        first = np.argmax(trig, 1)
        exit_off = np.where(any_t, np.minimum(first + 1, e), e)
        stopped = any_t
    exit_off = np.minimum(exit_off, np.maximum(last_valid, 0))
    exit_off = np.maximum(exit_off, 0)
    rows = np.arange(n)
    # exit price: scheduled horizon -> that session's close; stop -> the NEXT session's open
    px_exit = np.where(stopped, Ow[rows, exit_off], Cw[rows, exit_off])
    px_exit = np.where(np.isfinite(px_exit) & (px_exit > 0), px_exit, Cw[rows, exit_off])

    out = dict(picks=picks, si=si, fi=fi, t0=t0, e=e, W=W, shares=shares, fill=fill,
               exit_off=exit_off, exit_px=px_exit, stopped=stopped, Cw=Cw, Ow=Ow,
               live=live, exit_t=t0 + exit_off, entry_mode=entry, H=H)
    out["gross_ret"] = px_exit / fill - 1.0
    out["gross_pnl"] = shares * (px_exit - fill)
    out["notional_in"] = shares * fill
    out["notional_out"] = shares * px_exit
    out["hold_days"] = exit_off + (1 if entry == "open" else 0)
    return out


def daily_pnl(sim, T):
    """Scatter each position's daily mark-to-market P&L onto the session axis.

    Returns (gross_pnl_by_day, cost_base_by_day, exposure_by_day) where the cost
    series is at rate 1.0 so any cost level is a scalar multiple of it.
    """
    n = len(sim["si"]); W = sim["W"]
    off = np.arange(W)[None, :]
    live = off <= sim["exit_off"][:, None]                  # marked days
    px = sim["Cw"].copy()
    px[np.arange(n), sim["exit_off"]] = sim["exit_px"]
    prev = np.concatenate([sim["fill"][:, None], px[:, :-1]], 1)
    pnl = sim["shares"][:, None] * (px - prev)
    pnl = np.where(live, pnl, 0.0)
    val = np.where(live, sim["shares"][:, None] * px, 0.0)

    cost = np.zeros((n, W))
    cost[:, 0] += 0.5 * sim["shares"] * sim["fill"]
    cost[np.arange(n), sim["exit_off"]] += 0.5 * sim["shares"] * sim["exit_px"]

    days = np.minimum(sim["t0"][:, None] + off, T - 1)
    g = np.zeros(T); c = np.zeros(T); v = np.zeros(T); npos = np.zeros(T)
    m = live.ravel()
    np.add.at(g, days.ravel()[m], pnl.ravel()[m])
    np.add.at(c, days.ravel()[m], cost.ravel()[m])
    np.add.at(v, days.ravel()[m], val.ravel()[m])
    np.add.at(npos, days.ravel()[m], 1.0)
    return g, c, v, npos


# ---------------------------------------------------------------- statistics
def dd_curve(r):
    eq = np.cumprod(1.0 + r)
    return float((eq / np.maximum.accumulate(eq) - 1.0).min())


def perf(r, dates, label=""):
    r = np.asarray(r, "float64"); n = len(r)
    if n < 5 or not np.isfinite(r).all():
        r = np.nan_to_num(r)
    eq = np.cumprod(1.0 + r)
    yrs = n / 252.0
    sd = r.std(ddof=1)
    return {"label": label, "n_days": int(n),
            "total_simple_pct": float(r.sum() * 100),
            "total_compound_pct": float((eq[-1] - 1) * 100),
            "ann_return_pct": float(r.mean() * 252 * 100),
            "cagr_pct": float((eq[-1] ** (1 / max(yrs, 1e-9)) - 1) * 100),
            "vol_ann_pct": float(sd * np.sqrt(252) * 100),
            "sharpe": float(r.mean() / sd * np.sqrt(252)) if sd > 0 else None,
            "max_dd_pct": float(dd_curve(r) * 100),
            "skew": float(pd.Series(r).skew()), "kurt": float(pd.Series(r).kurt() + 3.0),
            "best_day_pct": float(r.max() * 100), "worst_day_pct": float(r.min() * 100)}


def month_blocks(dates):
    key = pd.PeriodIndex(pd.DatetimeIndex(dates), freq="M")
    codes, _ = pd.factorize(key, sort=True)
    order = np.argsort(codes, kind="stable")
    starts = np.searchsorted(codes[order], np.arange(codes.max() + 1))
    ends = np.append(starts[1:], len(order))
    return [order[a:b] for a, b in zip(starts, ends)]


def boot_month(vals, dates, stat, n=500, seed=7):
    """Month-block bootstrap CI of `stat(sample)`."""
    blocks = month_blocks(dates)
    rng = np.random.default_rng(seed)
    B = len(blocks)
    out = np.empty(n)
    for i in range(n):
        idx = np.concatenate([blocks[j] for j in rng.integers(0, B, B)])
        out[i] = stat(np.asarray(vals)[idx])
    return [float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))]


def newey_west_alpha(rb, rm, lags=21):
    """OLS rb = a + b*rm with Newey-West standard errors."""
    ok = np.isfinite(rb) & np.isfinite(rm)
    y = rb[ok]; x = rm[ok]; n = len(y)
    X = np.column_stack([np.ones(n), x])
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ (X.T @ y)
    u = y - X @ b
    S = (X * u[:, None]).T @ (X * u[:, None])
    for L in range(1, lags + 1):
        w = 1.0 - L / (lags + 1.0)
        A = (X[L:] * u[L:, None]).T @ (X[:-L] * u[:-L, None])
        S += w * (A + A.T)
    V = XtXi @ S @ XtXi
    se = np.sqrt(np.diag(V))
    return {"alpha_daily": float(b[0]), "alpha_ann_pct": float(b[0] * 252 * 100),
            "alpha_t_nw": float(b[0] / se[0]), "beta": float(b[1]),
            "beta_t_nw": float(b[1] / se[1]), "n": int(n), "nw_lags": lags,
            "r2": float(1 - u.var() / y.var())}


def deflated_sharpe(sr_ann, n_days, skew, kurt, n_trials, sr_trial_std_ann):
    """Bailey & Lopez de Prado deflated Sharpe probability."""
    from scipy.stats import norm
    sr = sr_ann / np.sqrt(252.0)                # per-observation
    v = max(sr_trial_std_ann, 1e-6) / np.sqrt(252.0)
    N = max(int(n_trials), 2)
    g = 0.5772156649
    sr0 = v * ((1 - g) * norm.ppf(1 - 1.0 / N) + g * norm.ppf(1 - 1.0 / (N * np.e)))
    den = np.sqrt(max(1 - skew * sr + (kurt - 1) / 4.0 * sr ** 2, 1e-9))
    z = (sr - sr0) * np.sqrt(max(n_days - 1, 1)) / den
    return {"dsr": float(norm.cdf(z)), "sr_ann": float(sr_ann),
            "expected_max_sr_ann": float(sr0 * np.sqrt(252)), "n_trials": N,
            "trial_sr_std_ann": float(sr_trial_std_ann)}
