#!/usr/bin/env python3
"""M-022 monitoring additions for validation condition C5 (REVAL-2, 2026-12-16). Called from code/monitor_m022.py; every
block is informational except the card's own retrain trigger (two consecutive calendar quarters of negative settled-vintage
rank IC -> AMBER). Nothing here can lower a verdict.
  1. scores archive: results/monitoring/scores_archive/<as_of>.parquet (symbol, score, atr_pct14, eligible) for every run.
  2. settled-vintage rank IC: Spearman(score, realised return next open -> close 21 sessions later) over the eligible universe of
     each archived vintage whose 21 sessions have passed; cached in results/monitoring/settled_ic.json; summary by quarter with a
     month-block bootstrap CI (vintages overlap, so the per-vintage count overstates the evidence).
  3. PSI panel: raw feature distributions of today's eligible universe vs the 2016-2025 walk-forward reference deciles
     (results/monitoring/psi_reference.json, built by code/build_psi_reference.py), and the score distribution vs the trailing
     60 archived sessions. Labels: < 0.10 stable, 0.10-0.25 watch, > 0.25 shift.
  4. rolling paired comparison with bench_mom121 (12-1 momentum / ATR, same selection, entry, hold and stop rules), from
     results/picks_log.json: last 20 paired vintages and all of them, month-block CI; the same for the picks' return vs SPY."""
import glob, json, os
import numpy as np, pandas as pd
from scipy.stats import spearmanr

PSI_FEATS = {"atr_pct14": "atr_pct14", "log_dv20": None, "rs_1m": "rs_1m", "rs_3m": "rs_3m", "px_52wh": "px_52wh", "px_sma200": "px_sma200", "beta_63": "beta_63"}

def block_ci(s, nb=1000, seed=7):
    """s: Series indexed by date. Month-block bootstrap 95% CI of the mean."""
    s = s.dropna()
    if len(s) < 6: return [None, None]
    mo = pd.DatetimeIndex(s.index).to_period("M"); g = [s.values[mo == m] for m in mo.unique()]
    if len(g) < 2: return [None, None]
    rng = np.random.RandomState(seed); b = [np.concatenate([g[i] for i in rng.randint(0, len(g), len(g))]).mean() for _ in range(nb)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]

def archive(mon, sc, as_of):
    arc = os.path.join(mon, "scores_archive"); os.makedirs(arc, exist_ok=True)
    p = os.path.join(arc, f"{as_of}.parquet")
    if not os.path.exists(p): sc[["symbol", "score", "atr_pct14", "eligible"]].to_parquet(p, index=False)
    return arc

def settled_ic(mon, arc, panel, dates):
    cache_p = os.path.join(mon, "settled_ic.json"); cache = json.load(open(cache_p)) if os.path.exists(cache_p) else {}
    didx = {pd.Timestamp(x): i for i, x in enumerate(dates)}
    for f in sorted(glob.glob(os.path.join(arc, "*.parquet"))):
        a = os.path.basename(f)[:-8]
        if a in cache: continue
        d0 = pd.Timestamp(a)
        if d0 not in didx or didx[d0] + 21 >= len(dates): continue
        e, x = pd.Timestamp(dates[didx[d0] + 1]), pd.Timestamp(dates[didx[d0] + 21])
        op = panel.loc[panel.date == e, ["symbol", "open"]]; cl = panel.loc[panel.date == x, ["symbol", "close"]]
        s = pd.read_parquet(f); s = s[s.eligible].merge(op, on="symbol").merge(cl, on="symbol")
        s = s[(s.open > 0) & (s.close > 0)]; r = s.close / s.open - 1
        if len(s) < 300: continue
        cache[a] = {"ic": float(spearmanr(s.score, r).correlation), "n": int(len(s)), "entry": str(e.date()), "exit": str(x.date()),
                    "top_decile_minus_univ_pct": float((r[s.score >= s.score.quantile(0.9)].mean() - r.mean()) * 100)}
    json.dump(cache, open(cache_p, "w"), indent=1)
    if not cache: return {"vintages": 0}
    ic = pd.Series({pd.Timestamp(k): v["ic"] for k, v in cache.items()}).sort_index()
    q = ic.groupby(ic.index.to_period("Q")).agg(["mean", "size"])
    quarters = {str(k): {"ic_mean": round(float(r["mean"]), 4), "vintages": int(r["size"])} for k, r in q.iterrows()}
    full = [k for k, r in q.iterrows() if r["size"] >= 20]        # a quarter counts for the trigger once it holds >= 20 settled vintages
    two_neg = len(full) >= 2 and all(q.loc[k, "mean"] < 0 for k in full[-2:])
    return {"vintages": int(len(ic)), "first": str(ic.index[0].date()), "last": str(ic.index[-1].date()), "ic_mean": float(ic.mean()), "ic_ci_block": block_ci(ic),
            "share_pos": float((ic > 0).mean()), "by_quarter": quarters, "two_full_quarters_negative": bool(two_neg),
            "note": "rank IC of the full eligible score vector vs the realised next-open -> 21st-close return; walk-forward 2016-25 IC +0.024"}

def psi(a, e_edges, e_share=None):
    a = pd.Series(a).dropna().values
    if len(a) < 100: return None
    edges = np.r_[-np.inf, e_edges, np.inf]; ac = np.histogram(a, edges)[0] / len(a)
    es = np.full(len(ac), 1.0 / len(ac)) if e_share is None else np.asarray(e_share)
    ac = np.clip(ac, 1e-4, None); es = np.clip(es, 1e-4, None)
    return float(np.sum((ac - es) * np.log(ac / es)))

def lab(v): return None if v is None else ("stable" if v < 0.10 else ("watch" if v <= 0.25 else "shift"))

def psi_panel(mon, arc, sc, as_of):
    out = {}
    ref_p = os.path.join(mon, "psi_reference.json")
    el = sc[sc.eligible].copy(); el["log_dv20"] = np.log(el.dvol_m * 1e6)
    if os.path.exists(ref_p):
        ref = json.load(open(ref_p))
        for f in PSI_FEATS:
            if f in ref["edges"] and f in el: v = psi(el[f], ref["edges"][f]); out[f] = {"psi": None if v is None else round(v, 4), "label": lab(v)}
        out["_reference"] = ref.get("window")
    prev = sorted(glob.glob(os.path.join(arc, "*.parquet")))
    prev = [p for p in prev if os.path.basename(p)[:-8] < as_of][-60:]
    if len(prev) >= 10:
        r = pd.concat([pd.read_parquet(p) for p in prev]); r = r[r.eligible].score
        edges = np.quantile(r, np.linspace(0.1, 0.9, 9)); v = psi(el.score, edges)
        out["score_vs_trailing"] = {"psi": None if v is None else round(v, 4), "label": lab(v), "sessions": len(prev)}
    vals = [v["psi"] for k, v in out.items() if isinstance(v, dict) and v.get("psi") is not None]
    out["psi_max"] = max(vals) if vals else None
    return out

def rolling_mom(log):
    rows = []
    for v in log["vintages"]:
        if not v.get("matured"): continue    # set by monitor_m022: 21 sessions after the list date (2026-12-18; early stop-outs alone biased this down)
        a = [p["ret"] for p in v["picks"] if p.get("settled")]; b = [p["ret"] for p in v.get("mom121", []) if p.get("settled")]
        s = [p["ret"] - (p.get("spy_now") or 0) for p in v["picks"] if p.get("settled")]
        if a: rows.append({"as_of": pd.Timestamp(v["as_of"]), "champ": np.mean(a), "mom": np.mean(b) if b else np.nan, "vs_spy": np.mean(s)})
    if not rows: return {}
    df = pd.DataFrame(rows).set_index("as_of").sort_index(); pr = df.dropna(subset=["mom"]); diff = (pr.champ - pr.mom)
    last = diff.tail(20)
    return {"paired_vintages": int(len(diff)), "diff_mean_pct": float(diff.mean() * 100) if len(diff) else None, "diff_ci_block_pct": [None if x is None else x * 100 for x in block_ci(diff)],
            "last20_diff_mean_pct": float(last.mean() * 100) if len(last) else None, "last20_share_champ_ahead": float((last > 0).mean()) if len(last) else None,
            "picks_vs_spy_mean_pct": float(df.vs_spy.mean() * 100), "picks_vs_spy_ci_block_pct": [None if x is None else x * 100 for x in block_ci(df.vs_spy)],
            "net_mean_ci_block_pct": [None if x is None else x * 100 for x in block_ci(df.champ)],
            "note": "vintages are daily and overlap (10 picks held 21 sessions each); CIs resample calendar months, not picks"}

def run(mon, sc, meta, panel, dates, log):
    out = {}
    arc = archive(mon, sc, meta["as_of"])
    for k, fn in (("settled_ic", lambda: settled_ic(mon, arc, panel, dates)), ("psi", lambda: psi_panel(mon, arc, sc, meta["as_of"])), ("vs_mom121_rolling", lambda: rolling_mom(log))):
        try: out[k] = fn()
        except Exception as e: out[k] = {"error": f"{type(e).__name__}: {e}"}
    return out
