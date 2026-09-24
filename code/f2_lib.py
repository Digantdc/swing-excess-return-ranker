#!/usr/bin/env python3
"""LANE F2 shared engine: exact per-date Spearman IC, month-block bootstrap, PSI, ranks."""
import json, os
import numpy as np

CACHE = os.environ.get("F2_CACHE", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "f2_cache"))


def load_cache():
    meta = json.load(open(os.path.join(CACHE, "cache_meta.json")))
    X = np.memmap(os.path.join(CACHE, "X.f32"), mode="r", dtype="float32", shape=tuple(meta["shape"]))
    aux = dict(np.load(os.path.join(CACHE, "aux.npz"), allow_pickle=True))
    return meta, X, aux


def _rank_block(A):
    """Column-wise average ranks of a (n,p) block; NaNs get NaN. Ties -> average rank.

    Fully vectorised (binary flags and count features are ~all ties, so a per-run loop is
    unusable here). NaNs are sorted to the top as their own tie run, then masked back out.
    """
    A = np.asarray(A, "float64")
    n, p = A.shape
    if n == 0:
        return A.copy()
    bad = ~np.isfinite(A)
    B = np.where(bad, np.inf, A)
    idx = np.argsort(B, axis=0, kind="stable")
    Bs = np.take_along_axis(B, idx, axis=0)
    new = np.empty((n, p), bool); new[0] = True
    np.not_equal(Bs[1:], Bs[:-1], out=new[1:])
    endf = np.empty((n, p), bool); endf[-1] = True
    endf[:-1] = new[1:]
    ar = np.arange(n, dtype="float64")[:, None]
    first = np.maximum.accumulate(np.where(new, ar, 0.0), axis=0)
    last = np.minimum.accumulate(np.where(endf, ar, float(n))[::-1], axis=0)[::-1]
    rs = (first + last) * 0.5 + 1.0
    rk = np.empty((n, p), "float64")
    np.put_along_axis(rk, idx, rs, axis=0)
    rk[bad] = np.nan
    return rk


def date_ic(X, y, starts, rows=None, min_n=30, cols=None):
    """Exact per-date Spearman IC of every column of X against y.

    For each column the y-ranks are recomputed on that column's non-missing subset, so a
    30%-covered feature is scored against the ranking of the names it actually covers.
    Returns (ic[n_dates, p], nobs[n_dates, p]).
    """
    p = X.shape[1] if cols is None else len(cols)
    nd = len(starts) - 1
    ic = np.full((nd, p), np.nan, "float64")
    nob = np.zeros((nd, p), "int32")
    for d in range(nd):
        a, b = starts[d], starts[d + 1]
        sl = slice(a, b)
        yv = y[sl]
        Xb = X[sl] if cols is None else np.asarray(X[sl])[:, cols]
        Xb = np.asarray(Xb, "float64")
        if rows is not None:
            keep = rows[sl]
            if keep.sum() < min_n:
                continue
            yv = yv[keep]; Xb = Xb[keep]
        ok = np.isfinite(yv)
        if ok.sum() < min_n:
            continue
        yv = yv[ok]; Xb = Xb[ok]
        n = len(yv)
        M = np.isfinite(Xb)
        cnt = M.sum(0)
        live = cnt >= min_n
        if not live.any():
            continue
        # y-rank restricted to each column's coverage, via one sort of y
        o = np.argsort(yv, kind="stable")
        Ms = M[o]
        cs = np.cumsum(Ms, axis=0, dtype="float64")
        yr = np.empty_like(cs)
        yr[o] = cs
        xr = _rank_block(np.where(M, Xb, np.nan))
        xr = np.where(M, xr, 0.0); yr = np.where(M, yr, 0.0)
        nj = cnt.astype("float64")
        sx = xr.sum(0); sy = yr.sum(0)
        sxx = (xr * xr).sum(0); syy = (yr * yr).sum(0); sxy = (xr * yr).sum(0)
        num = nj * sxy - sx * sy
        den = np.sqrt(np.maximum(nj * sxx - sx * sx, 0) * np.maximum(nj * syy - sy * sy, 0))
        with np.errstate(invalid="ignore", divide="ignore"):
            v = np.where((den > 0) & live, num / den, np.nan)
        ic[d] = v
        nob[d] = np.where(live, cnt, 0)
    return ic, nob


def block_ci(ic, ym_by_date, n_draw=300, seed=7, q=(2.5, 97.5)):
    """Month-block bootstrap of the mean IC: resample calendar months with replacement."""
    rs = np.random.default_rng(seed)
    months = np.unique(ym_by_date)
    idx_by_month = [np.where(ym_by_date == m)[0] for m in months]
    nm = len(months)
    mmean = np.full((nm, ic.shape[1]), np.nan)
    for i, ix in enumerate(idx_by_month):
        with np.errstate(invalid="ignore"):
            mmean[i] = np.nanmean(ic[ix], 0)
    draws = np.empty((n_draw, ic.shape[1]))
    for b in range(n_draw):
        pick = rs.integers(0, nm, nm)
        with np.errstate(invalid="ignore"):
            draws[b] = np.nanmean(mmean[pick], 0)
    lo, hi = np.nanpercentile(draws, q, axis=0)
    return lo, hi


def psi(a, b, bins=10, nan_bin=True):
    """Population stability index of b vs a. NaN forms its own bin when nan_bin."""
    a = np.asarray(a, "float64"); b = np.asarray(b, "float64")
    fa = np.isfinite(a); fb = np.isfinite(b)
    if fa.sum() < 100 or fb.sum() < 100:
        return np.nan
    qs = np.nanpercentile(a[fa], np.linspace(0, 100, bins + 1))
    qs = np.unique(qs)
    if len(qs) < 3:
        return np.nan
    edges = np.concatenate(([-np.inf], qs[1:-1], [np.inf]))
    ha = np.histogram(a[fa], edges)[0].astype("float64")
    hb = np.histogram(b[fb], edges)[0].astype("float64")
    if nan_bin:
        ha = np.append(ha, (~fa).sum()); hb = np.append(hb, (~fb).sum())
    pa = ha / ha.sum(); pb = hb / hb.sum()
    eps = 1e-6
    pa = np.clip(pa, eps, None); pb = np.clip(pb, eps, None)
    return float(np.sum((pb - pa) * np.log(pb / pa)))


def within_date_rank(X, starts, cols):
    """Within-date pct ranks (0..1, NaN preserved) of the given columns."""
    out = np.full((X.shape[0], len(cols)), np.nan, "float32")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        Xb = np.asarray(X[a:b])[:, cols].astype("float64")
        r = _rank_block(Xb)
        cnt = np.isfinite(Xb).sum(0).astype("float64")
        with np.errstate(invalid="ignore", divide="ignore"):
            out[a:b] = (r / np.where(cnt > 0, cnt + 1, np.nan)).astype("float32")
    return out


def tercile_mask(X, starts, col, k=3):
    """Within-date k-tiles of one column: int8 codes 0..k-1, -1 where missing."""
    out = np.full(X.shape[0], -1, "int8")
    for d in range(len(starts) - 1):
        a, b = starts[d], starts[d + 1]
        v = np.asarray(X[a:b, col], "float64")
        m = np.isfinite(v)
        if m.sum() < 3 * k:
            continue
        r = _rank_block(v[m][:, None])[:, 0]
        code = np.minimum((r - 1) * k // m.sum(), k - 1).astype("int8")
        o = out[a:b]; o[m] = code; out[a:b] = o
    return out
