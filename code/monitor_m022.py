#!/usr/bin/env python3
"""M-022 monitoring: freshness (as_of = panel end), coverage, top-30 overlap with the previous run, settled 21-session outcomes of
the weekly picks (entry next open; disaster stop 3xATR on closes; vs SPY) against the walk-forward bands; verdict first.
Writes results/monitoring/latest.json, appends results/picks_log.json and results/monitoring/history.jsonl."""
import json, os, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RES = os.path.join(ROOT, "results"); MON = os.path.join(RES, "monitoring"); os.makedirs(MON, exist_ok=True)
sc = pd.read_csv(os.path.join(RES, "scores_today.csv")); meta = json.load(open(os.path.join(RES, "scores_meta.json")))
panel = pd.read_parquet(os.path.join(ROOT, "data", "panel.parquet"), columns=["symbol", "date", "open", "close", "low"]); dates = np.sort(panel.date.unique()); last = pd.Timestamp(dates[-1])
bm = pd.read_parquet(os.path.join(os.path.dirname(ROOT), "sp500-dashboard", "data", "benchmarks.parquet")); spy = bm[bm.symbol == "SPY"].set_index("date").close
alerts = []; lvl = {"GREEN": 0, "AMBER": 1, "RED": 2}; verdict = "GREEN"
def raise_(level, code, text):
    global verdict; alerts.append({"level": level, "code": code, "text": text}); verdict = max(verdict, level, key=lambda x: lvl[x])
if pd.Timestamp(meta["as_of"]) != last: raise_("RED", "stale", f"scores as_of {meta['as_of']} but the panel ends {last.date()}")
hist_p = os.path.join(MON, "history.jsonl"); hist = [json.loads(l) for l in open(hist_p)] if os.path.exists(hist_p) else []
if meta["scored"] < 0.9 * np.median([h["scored"] for h in hist[-20:]] or [meta["scored"]]): raise_("AMBER", "coverage", f"scored {meta['scored']} < 90% of the trailing median")
top30 = sc[sc.eligible].sort_values("rank_ra").symbol.head(30).tolist(); prev = next((h["top30"] for h in reversed(hist) if h.get("as_of") != meta["as_of"]), [])
overlap = len(set(top30) & set(prev)) / 30 if prev else None
if overlap is not None and overlap < 0.3: raise_("AMBER", "instability", f"top-30 overlap with the previous run {overlap:.0%}")
log_p = os.path.join(RES, "picks_log.json"); log = json.load(open(log_p)) if os.path.exists(log_p) else {"_doc": "M-022 picks by vintage (top-10 by score/ATR one per sector); entry next open; hold 21; stop 3xATR on closes; never deleted", "vintages": []}
if not any(v["as_of"] == meta["as_of"] for v in log["vintages"]):
    log["vintages"].append({"as_of": meta["as_of"], "champion": meta["champion"], "picks": [{"symbol": r.symbol, "rank_ra": int(r.rank_ra), "score": float(r.score), "atr_pct": float(r.atr_pct14)} for _, r in sc[sc.pick].iterrows()]})
def settle(v):
    d0 = pd.Timestamp(v["as_of"])
    for p in v["picks"]:
        if p.get("settled"): continue
        b = panel[(panel.symbol == p["symbol"]) & (panel.date > d0)].sort_values("date").head(22)
        if b.empty: continue
        E = float(b.open.iloc[0]); stop = E * (1 - 3 * p["atr_pct"]); out = None
        for k in range(min(21, len(b))):
            if b.close.iloc[k] < stop and k + 1 < len(b): out = (b.open.iloc[k + 1] / E - 1 - 0.0025, k + 2, True); break
        if out is None and len(b) >= 21: out = (b.close.iloc[20] / E - 1 - 0.0025, 21, False)
        s0 = spy.reindex([b.date.iloc[0]]).iloc[0] if b.date.iloc[0] in spy.index else np.nan; s1 = spy.reindex([b.date.iloc[min(20, len(b) - 1)]]).iloc[0] if b.date.iloc[min(20, len(b) - 1)] in spy.index else np.nan
        p["entry_open"] = E; p["sessions"] = int(len(b)); p["ret_now"] = float(b.close.iloc[-1] / E - 1); p["spy_now"] = float(s1 / s0 - 1) if not (np.isnan(s0) or np.isnan(s1)) else None
        if out: p["ret"], p["exit_k"], p["stopped"], p["settled"] = float(out[0]), int(out[1]), bool(out[2]), True
for v in log["vintages"]: settle(v)
json.dump(log, open(log_p, "w"), indent=1)
rows = [{"as_of": v["as_of"], **p} for v in log["vintages"] for p in v["picks"] if p.get("settled")]; outcome = {}
if rows:
    oc = pd.DataFrame(rows); outcome = {"settled": int(len(oc)), "vintages": int(oc.as_of.nunique()), "mean_net_pct": float(oc.ret.mean() * 100), "median_pct": float(oc.ret.median() * 100), "share_pos": float((oc.ret > 0).mean()), "stopped_share": float(oc.stopped.mean()), "vs_spy_pct": float((oc.ret - oc.spy_now.fillna(0)).mean() * 100)}
    if len(oc) >= 60 and oc.ret.mean() + 1.96 * oc.ret.std() / np.sqrt(len(oc)) < 0: raise_("RED", "outcomes", f"settled mean net return {oc.ret.mean()*100:+.2f}% with CI below zero — suspend and retrain")
rec = {"as_of": meta["as_of"], "verdict": verdict, "alerts": alerts, "scored": meta["scored"], "eligible": meta["eligible"], "top30": top30, "overlap_prev": overlap, "outcomes": outcome, "regime": meta.get("regime"), "champion": meta["champion"], "ts": time.strftime("%Y-%m-%d %H:%M"),
       "triggers": {"stale": "RED — do not use the list", "coverage<90%": "AMBER — inspect the panel refresh", "overlap<30%": "AMBER — inspect inputs", "settled net return CI<0 (n>=60)": "RED — suspend + retrain", "retrain": "quarterly, or two consecutive quarters of negative walk-forward IC on settled vintages"}}
json.dump(rec, open(os.path.join(MON, "latest.json"), "w"), indent=1)
with open(hist_p, "a") as f: f.write(json.dumps({k: rec[k] for k in ("as_of", "verdict", "scored", "eligible", "top30", "overlap_prev", "ts")}) + "\n")
print(f"monitor {meta['as_of']}: {verdict} | scored {meta['scored']} eligible {meta['eligible']} overlap {overlap} outcomes {outcome} alerts {[a['code'] for a in alerts]}")
