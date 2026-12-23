#!/usr/bin/env python3
"""M-022 monitoring: freshness (as_of = panel end), coverage, score rank correlation with the previous session (fault detector; top-30 overlap informational), settled 21-session outcomes of
the weekly picks (entry next open; disaster stop 3xATR on closes; vs SPY) against the walk-forward bands; verdict first.
Writes results/monitoring/latest.json, appends results/picks_log.json and results/monitoring/history.jsonl."""
import json, os, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES = os.path.join(ROOT, "results"); MON = os.path.join(RES, "monitoring"); os.makedirs(MON, exist_ok=True)
sc = pd.read_csv(os.path.join(RES, "scores_today.csv")); meta = json.load(open(os.path.join(RES, "scores_meta.json")))
panel = pd.read_parquet(os.path.join(ROOT, "data", "panel.parquet"), columns=["symbol", "date", "open", "close", "low"]); dates = np.sort(panel.date.unique()); last = pd.Timestamp(dates[-1])
bm = pd.read_parquet(os.path.join(os.environ.get("COCKPIT_DIR", os.path.join(os.path.dirname(ROOT), "sp500-dashboard")), "data", "benchmarks.parquet")); spy = bm[bm.symbol == "SPY"].set_index("date").close
alerts = []; lvl = {"GREEN": 0, "AMBER": 1, "RED": 2}; verdict = "GREEN"
def raise_(level, code, text):
    global verdict; alerts.append({"level": level, "code": code, "text": text}); verdict = max(verdict, level, key=lambda x: lvl[x])
if pd.Timestamp(meta["as_of"]) != last: raise_("RED", "stale", f"scores as_of {meta['as_of']} but the panel ends {last.date()}")
hist_p = os.path.join(MON, "history.jsonl"); hist = [json.loads(l) for l in open(hist_p)] if os.path.exists(hist_p) else []
if meta["scored"] < 0.9 * np.median([h["scored"] for h in hist[-20:]] or [meta["scored"]]): raise_("AMBER", "coverage", f"scored {meta['scored']} < 90% of the trailing median")
top30 = sc[sc.eligible].sort_values("rank_ra").symbol.head(30).tolist(); prev = next((h["top30"] for h in reversed(hist) if h.get("as_of") != meta["as_of"]), [])
overlap = len(set(top30) & set(prev)) / 30 if prev else None      # informational only: baseline mean 27%/day (code/stability_probe.py, 2026-09-10) — score/ATR flips low-ATR names on a sign change
prev_p = os.path.join(MON, "scores_prev.parquet"); rho_prev = None    # fault detector: whole-universe score rank correlation with the previous session (baseline 0.69–0.92)
if os.path.exists(prev_p):
    pv = pd.read_parquet(prev_p)
    if str(pv.as_of.iloc[0]) != meta["as_of"]:
        m = sc[sc.eligible][["symbol", "score"]].merge(pv[pv.eligible][["symbol", "score"]], on="symbol", suffixes=("", "_prev"))
        if len(m) >= 500: rho_prev = float(m.score.rank().corr(m.score_prev.rank()))
        if rho_prev is not None and rho_prev < 0.5: raise_("AMBER", "instability", f"score rank correlation with the previous session {rho_prev:.2f} (baseline 0.69–0.92) — inspect the panel refresh")
sc[["symbol", "score", "atr_pct14", "eligible"]].assign(as_of=meta["as_of"]).to_parquet(prev_p, index=False)
notes_p = os.path.join(MON, "notes.json"); notes = json.load(open(notes_p)) if os.path.exists(notes_p) else {}    # analyst annotations by as_of
log_p = os.path.join(RES, "picks_log.json"); log = json.load(open(log_p)) if os.path.exists(log_p) else {"_doc": "M-022 picks by vintage (top-10 by score/ATR one per sector); entry next open; hold 21; stop 3xATR on closes; never deleted", "vintages": []}
if not any(v["as_of"] == meta["as_of"] for v in log["vintages"]):
    atr = dict(zip(sc.symbol, sc.atr_pct14))    # C5: the 12-1 momentum/ATR benchmark picks are stored and settled beside the champion's, per vintage
    log["vintages"].append({"as_of": meta["as_of"], "champion": meta["champion"], "picks": [{"symbol": r.symbol, "rank_ra": int(r.rank_ra), "score": float(r.score), "atr_pct": float(r.atr_pct14)} for _, r in sc[sc.pick].iterrows()],
                            "mom121": [{"symbol": x, "atr_pct": float(atr.get(x, np.nan))} for x in meta.get("bench_mom121_picks", [])]})
def settle(v):
    d0 = pd.Timestamp(v["as_of"])
    for p in v["picks"] + v.get("mom121", []):
        if p.get("settled") or not np.isfinite(p.get("atr_pct", np.nan)): continue
        b = panel[(panel.symbol == p["symbol"]) & (panel.date > d0)].sort_values("date").head(22)
        if b.empty: continue
        E = float(b.open.iloc[0]); stop = E * (1 - 3 * p["atr_pct"]); out = None
        for k in range(min(21, len(b))):
            if b.close.iloc[k] < stop and k + 1 < len(b): out = (b.open.iloc[k + 1] / E - 1 - 0.0025, k + 2, True); break
        if out is None and len(b) >= 21: out = (b.close.iloc[20] / E - 1 - 0.0025, 21, False)
        s0 = spy.reindex([b.date.iloc[0]]).iloc[0] if b.date.iloc[0] in spy.index else np.nan; s1 = spy.reindex([b.date.iloc[min(20, len(b) - 1)]]).iloc[0] if b.date.iloc[min(20, len(b) - 1)] in spy.index else np.nan
        p["entry_open"] = E; p["sessions"] = int(len(b)); p["ret_now"] = float(b.close.iloc[-1] / E - 1); p["spy_now"] = float(s1 / s0 - 1) if not (np.isnan(s0) or np.isnan(s1)) else None
        if out: p["ret"], p["exit_k"], p["stopped"], p["settled"] = float(out[0]), int(out[1]), bool(out[2]), True
for v in log["vintages"]:    # matured = 21 sessions after the list date have passed; outcomes count matured lists only (2026-12-18: stop-outs settle early and winners do not, so unmatured lists biased the outcome down)
    settle(v); v["matured"] = int((dates > np.datetime64(pd.Timestamp(v["as_of"]))).sum()) >= 21
json.dump(log, open(log_p, "w"), indent=1)
rows = [{"as_of": v["as_of"], **p} for v in log["vintages"] if v.get("matured") for p in v["picks"] if p.get("settled")]; outcome = {}
early = sum(1 for v in log["vintages"] if not v.get("matured") for p in v["picks"] if p.get("settled"))
rows_m = [{"as_of": v["as_of"], **p} for v in log["vintages"] if v.get("matured") for p in v.get("mom121", []) if p.get("settled")]
if rows:
    oc = pd.DataFrame(rows); outcome = {"settled": int(len(oc)), "vintages": int(oc.as_of.nunique()), "mean_net_pct": float(oc.ret.mean() * 100), "median_pct": float(oc.ret.median() * 100), "share_pos": float((oc.ret > 0).mean()), "stopped_share": float(oc.stopped.mean()), "vs_spy_pct": float((oc.ret - oc.spy_now.fillna(0)).mean() * 100), "basis": "lists that have run their 21 sessions", "early_stopouts_excluded": int(early)}
    if rows_m:    # paired by vintage: champion picks minus the 12-1 momentum picks, same entry/hold/stop rules
        om = pd.DataFrame(rows_m); pv = oc.groupby("as_of").ret.mean(); pm = om.groupby("as_of").ret.mean(); both = pv.index.intersection(pm.index)
        outcome.update({"mom121_settled": int(len(om)), "mom121_mean_net_pct": float(om.ret.mean() * 100), "vs_mom121_pct": float((pv[both] - pm[both]).mean() * 100) if len(both) else None, "paired_vintages": int(len(both))})
    # every list is stamped with the fit that made it. A replaced fit's lists keep the red light on until the served fit has 60 settled picks of its own.
    oc["fit"] = oc.as_of.map({v["as_of"]: v.get("champion") for v in log["vintages"]}); own = oc[oc.fit == meta["champion"]]; judged = own if len(own) >= 60 else oc
    outcome["by_fit"] = {k: {"settled": int(len(g)), "vintages": int(g.as_of.nunique()), "first": g.as_of.min(), "last": g.as_of.max(), "mean_net_pct": float(g.ret.mean() * 100), "vs_spy_pct": float((g.ret - g.spy_now.fillna(0)).mean() * 100)} for k, g in oc.groupby("fit")}
    old_fits = sorted(set(judged.fit) - {meta["champion"]})
    if len(judged) >= 60 and judged.ret.mean() + 1.96 * judged.ret.std() / np.sqrt(len(judged)) < 0: raise_("RED", "outcomes", f"settled mean net return {judged.ret.mean()*100:+.2f}% with CI below zero — " + ("suspend and retrain" if not old_fits else f"mostly lists of the replaced fit {', '.join(old_fits)}; the served fit {meta['champion']} has {len(own)} settled picks so far"))
try:    # C5 (REVAL-2 2026-12-16): scores archive, settled-vintage rank IC, PSI panel, rolling paired comparison with 12-1 momentum
    import sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import monitor_c5; c5 = monitor_c5.run(MON, sc, meta, panel, dates, log)
except Exception as e: c5 = {"error": f"{type(e).__name__}: {e}"}
if c5.get("settled_ic", {}).get("two_full_quarters_negative"): raise_("AMBER", "retrain_trigger", "settled-vintage rank IC negative in two consecutive full quarters — the card's retrain trigger")
rec = {"as_of": meta["as_of"], "verdict": verdict, "alerts": alerts, "scored": meta["scored"], "eligible": meta["eligible"], "top30": top30, "overlap_prev": overlap, "rank_rho_prev": rho_prev, "note": notes.get(meta["as_of"]), "outcomes": outcome, "mom121_today": meta.get("bench_mom121_picks", []), "regime": meta.get("regime"), "champion": meta["champion"], "c5": c5, "ts": time.strftime("%Y-%m-%d %H:%M"),
       "triggers": {"stale": "RED — do not use the list", "coverage<90%": "AMBER — inspect the panel refresh", "score rank rho vs previous session<0.5": "AMBER — inspect the panel refresh (top-30 overlap is informational: baseline 27%/day under the score/ATR rule)", "settled net return CI<0 (n>=60)": "RED — suspend + retrain", "retrain": "quarterly, or two consecutive quarters of negative walk-forward IC on settled vintages", "settled-vintage IC < 0 in two consecutive full quarters": "AMBER — retrain trigger (c5.settled_ic)", "note on the outcomes RED": "matured lists only since 2026-12-18; it tests the ABSOLUTE net return of the picks with an iid CI over overlapping daily vintages; the model targets excess return — read c5.vs_mom121_rolling and c5.settled_ic beside it"}}
json.dump(rec, open(os.path.join(MON, "latest.json"), "w"), indent=1)
with open(hist_p, "a") as f: f.write(json.dumps({k: rec[k] for k in ("as_of", "verdict", "scored", "eligible", "top30", "overlap_prev", "rank_rho_prev", "note", "outcomes", "mom121_today", "c5", "ts")}) + "\n")
print(f"monitor {meta['as_of']}: {verdict} | scored {meta['scored']} eligible {meta['eligible']} overlap {overlap} outcomes {outcome} alerts {[a['code'] for a in alerts]}")
