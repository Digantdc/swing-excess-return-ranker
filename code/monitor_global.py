#!/usr/bin/env python3
"""M-022 v2 — per-bloc monitor for the global lists (SPEC §4.3 / G6). Reads results/global/scores_latest.csv, picks_latest.json, picks_log.jsonl
and the dashboard panel. Leading: freshness (bloc as_of vs the market's panel sessions, counted in SESSIONS — see sessions()), the as_of
bar's volume vs its own 20-session median (a bar frozen mid-session reads far below 1), coverage (eligible names vs the walk-forward median),
seed rank agreement, list turnover vs the previous vintage. Lagging: settled 21-session outcomes of every logged vintage (net of 0.25%,
3xATR disaster stop approximated on closes) vs the market EW universe. Verdict GREEN/AMBER/RED first (RED = a bloc >= 2 sessions stale),
then actions. Writes results/monitoring/global_latest.json and appends global_history.jsonl. Never raises.
Freshness rule (2026-09-24): the cockpit's patcher upserts each symbol's CURRENT bar, so at the 10:05/12:05 SGT runs the panel's newest date
for the Asian markets is today's intraday partial bar, which score_global.py deliberately skips (last complete session). One session of lag
is therefore normal and the alert fires at >= 2. The old rule (calendar days from the panel's newest date > 5) fired a false RED on
2026-09-24: Japan's 09-21..23 exchange holidays plus the 09-24 partial bar = 6 days but 1 session. Days are kept as information only."""
import json, os, time, traceback
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT); OUTD = os.path.join(ROOT, "results", "global"); MON = os.path.join(ROOT, "results", "monitoring"); os.makedirs(MON, exist_ok=True)
COCKPIT = os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard"))       # the cockpit checkout holding the TradingView-built panel
COST = 0.0025; STALE_SESSIONS = 2; PARTIAL_VOL = 0.5
def sessions(px):
    """market -> DatetimeIndex of panel sessions: dates on which >= 50% of the market's rolling 21-date median name count has a bar — the
    rule build_dataset_mkt.py applies before building features, so the dates the builder drops (holidays with stray bars, sessions the
    current-bar patcher never captured) are not sessions here either."""
    out = {}
    for mk, s in px.groupby(["market", "date"]).symbol.nunique().groupby(level=0):
        s = s.droplevel(0).sort_index(); med = s.rolling(21, center=True, min_periods=5).median(); out[mk] = pd.DatetimeIndex(s.index[s >= 0.5 * med])
    return out
def asof_volume_ratio(px, syms, asof, ses):
    """median over the bloc's names of volume(as_of) / their median volume over the 20 prior sessions; None when < 20 names qualify."""
    prior = ses[ses < asof][-20:]
    if len(prior) < 10: return None
    w = px[px.symbol.isin(syms) & (px.date.isin(prior) | (px.date == asof))].pivot_table(index="date", columns="symbol", values="volume", aggfunc="last")
    if asof not in w.index: return None
    ref = w.loc[w.index < asof].median(); cur = w.loc[asof]; ok = (ref > 0) & cur.notna()
    return float((cur[ok] / ref[ok]).median()) if int(ok.sum()) >= 20 else None
def main():
    picks = json.load(open(os.path.join(OUTD, "picks_latest.json"))); S = pd.read_csv(os.path.join(OUTD, "scores_latest.csv")); meta = json.load(open(os.path.join(OUTD, "scores_meta.json")))
    log = [json.loads(l) for l in open(os.path.join(OUTD, "picks_log.jsonl"))] if os.path.exists(os.path.join(OUTD, "picks_log.jsonl")) else []
    first = min([pd.Timestamp(v["as_of"]) for rec in log for v in rec["blocs"].values()] + [pd.Timestamp(v["as_of"]) for v in picks.values()])
    px = pd.read_parquet(os.path.join(COCKPIT, "data", "ohlcv.parquet"), columns=["symbol", "date", "close", "volume"], filters=[("date", ">=", first - pd.Timedelta(days=150))])
    uni = pd.read_csv(os.path.join(COCKPIT, "data", "universe.csv")); px["market"] = px.symbol.map(dict(zip(uni.symbol, uni.region))); px = px[px.close > 0]
    ses_by = sessions(px); stale = []; alerts = []; blocs = {}
    wfm = {}
    try:
        wf = json.load(open(os.path.join(ROOT, "results", "walkforward_global.json"))); ch = json.load(open(os.path.join(OUTD, "champion.json")))["champion"]
        wfm = {m: v["names_per_date_median"] for m, v in wf[ch]["pooled"]["per_market"].items()}
    except Exception: pass
    prev = log[-2]["blocs"] if len(log) >= 2 else {}
    for b, v in picks.items():
        mk = "Germany" if b == "Europe" else b; ses = ses_by.get(mk); asof = pd.Timestamp(v["as_of"])
        lag_s = int((ses > asof).sum()) if ses is not None else None; lag = int((ses.max() - asof).days) if ses is not None and len(ses) else None
        vr = None
        try: vr = asof_volume_ratio(px, set(S.symbol[(S.bloc == b) & (S.market == mk)]), asof, ses) if ses is not None else None
        except Exception: pass
        sub = S[S.bloc == b]; cov = float(v["n_eligible"] / max(wfm.get(mk, v["n_eligible"]), 1)) if b != "Europe" else None
        ov = None
        if b in prev and prev[b]["picks"] and v["picks"]: ov = len(set(prev[b]["picks"]) & set(v["picks"])) / max(len(v["picks"]), 1)
        rho = float(sub.seed_rho.iloc[0]) if len(sub) and pd.notna(sub.seed_rho.iloc[0]) else None
        blocs[b] = {"as_of": v["as_of"], "status": v["status"], "validation": v.get("validation"), "n_eligible": v["n_eligible"], "panel_lag_sessions": lag_s, "panel_lag_days": lag,
                    "asof_volume_ratio": vr, "coverage_vs_wf": cov, "overlap_prev": ov, "seed_rho": rho, "n_picks": len(v["picks"]), "n_challenger": len(v.get("challenger_picks", []))}
        if lag_s is not None and lag_s >= STALE_SESSIONS: stale.append(f"{b}: as_of {v['as_of']} is {lag_s} panel sessions behind ({ses.max().date()}; {lag} days)")
        if vr is not None and vr < PARTIAL_VOL: alerts.append(f"{b}: as_of bar volume {vr:.2f}x its 20-session median — likely an intraday bar the cockpit never completed")
        if cov is not None and cov < 0.7: alerts.append(f"{b}: eligible names {v['n_eligible']} < 70% of the walk-forward median")
        if rho is not None and rho < 0.7: alerts.append(f"{b}: seed rank agreement {rho:.2f} < 0.70")
    # settled outcomes: every vintage whose 21st session after entry has passed
    settled = []
    for rec in log:
        for b, v in rec["blocs"].items():
          for lst, tag in ((v.get("picks", []), "production"), (v.get("challenger_picks", []), "challenger")):
            if not lst: continue
            f = pd.Timestamp(v["as_of"]); mk = None
            for s in lst:
                p = px[px.symbol == s].sort_values("date"); i = p.index[p.date > f]
                if len(i) < 22: continue
                bars = p.loc[i[:22]]; entry = float(bars.close.iloc[0]); path = bars.close.values / entry - 1; atr = float(S[S.symbol == s].atr_pct14.iloc[0]) if (S.symbol == s).any() else 0.05
                stop_hit = np.where(path[:21] <= -3 * atr)[0]; ret = (-3 * atr if len(stop_hit) else path[21]) - COST
                settled.append({"bloc": b, "list": tag, "as_of": v["as_of"], "symbol": s, "net": float(ret), "stopped": bool(len(stop_hit))})
    st = pd.DataFrame(settled); outcomes = {}
    if len(st):
        for (b, tag), g in st.groupby(["bloc", "list"]): outcomes[f"{b}/{tag}"] = {"settled": int(len(g)), "vintages": int(g.as_of.nunique()), "mean_net_pct": float(g.net.mean() * 100), "share_pos": float((g.net > 0).mean()), "stopped_share": float(g.stopped.mean())}
    verdict = "RED" if stale else ("AMBER" if alerts else "GREEN"); alerts = stale + alerts
    out = {"as_of": meta.get("ts"), "verdict": verdict, "alerts": alerts, "blocs": blocs, "outcomes": outcomes, "champion": meta.get("champion"), "ts": time.strftime("%Y-%m-%d %H:%M"),
           "freshness_rule": f"lag counted in panel sessions (>= 50% of the rolling median name count); RED at >= {STALE_SESSIONS} sessions; days informational"}
    json.dump(out, open(os.path.join(MON, "global_latest.json"), "w"), indent=1)
    with open(os.path.join(MON, "global_history.jsonl"), "a") as fh: fh.write(json.dumps(out) + "\n")
    print(f"monitor global {out['as_of']}: {verdict} | " + "; ".join(f"{b} {v['status']} n={v['n_eligible']} lag={v['panel_lag_sessions']}s ov={v['overlap_prev']}" for b, v in blocs.items()) + f" | outcomes {outcomes} | alerts {alerts}")
if __name__ == "__main__":
    try: main()
    except Exception as e: print("monitor global FAILED:", e); traceback.print_exc()
