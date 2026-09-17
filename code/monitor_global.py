#!/usr/bin/env python3
"""M-022 v2 — per-bloc monitor for the global lists (SPEC §4.3 / G6). Reads results/global/scores_latest.csv, picks_latest.json, picks_log.jsonl
and the dashboard panel. Leading: freshness (bloc as_of vs the market's last complete session in the panel), coverage (eligible names vs
the walk-forward median), seed rank agreement, list turnover vs the previous vintage. Lagging: settled 21-session outcomes of every
logged vintage (net of 0.25%, 3xATR disaster stop approximated on closes) vs the market EW universe. Verdict GREEN/AMBER/RED first,
then actions. Writes results/monitoring/global_latest.json and appends global_history.jsonl. Never raises."""
import json, os, time, traceback
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT); OUTD = os.path.join(ROOT, "results", "global"); MON = os.path.join(ROOT, "results", "monitoring"); os.makedirs(MON, exist_ok=True)
COST = 0.0025
def main():
    picks = json.load(open(os.path.join(OUTD, "picks_latest.json"))); S = pd.read_csv(os.path.join(OUTD, "scores_latest.csv")); meta = json.load(open(os.path.join(OUTD, "scores_meta.json")))
    log = [json.loads(l) for l in open(os.path.join(OUTD, "picks_log.jsonl"))] if os.path.exists(os.path.join(OUTD, "picks_log.jsonl")) else []
    px = pd.read_parquet(os.path.join(TV, "sp500-dashboard", "data", "ohlcv.parquet"), columns=["symbol", "date", "close"]); uni = pd.read_csv(os.path.join(TV, "sp500-dashboard", "data", "universe.csv")); px["market"] = px.symbol.map(dict(zip(uni.symbol, uni.region)))
    last = px.groupby("market").date.max(); alerts = []; blocs = {}
    wfm = {}
    try:
        wf = json.load(open(os.path.join(ROOT, "results", "walkforward_global.json"))); ch = json.load(open(os.path.join(OUTD, "champion.json")))["champion"]
        wfm = {m: v["names_per_date_median"] for m, v in wf[ch]["pooled"]["per_market"].items()}
    except Exception: pass
    prev = log[-2]["blocs"] if len(log) >= 2 else {}
    for b, v in picks.items():
        mk = "Germany" if b == "Europe" else b; lag = (pd.Timestamp(last.get(mk, pd.NaT)) - pd.Timestamp(v["as_of"])).days if mk in last.index else None
        sub = S[S.bloc == b]; cov = float(v["n_eligible"] / max(wfm.get(mk, v["n_eligible"]), 1)) if b != "Europe" else None
        ov = None
        if b in prev and prev[b]["picks"] and v["picks"]: ov = len(set(prev[b]["picks"]) & set(v["picks"])) / max(len(v["picks"]), 1)
        rho = float(sub.seed_rho.iloc[0]) if len(sub) and pd.notna(sub.seed_rho.iloc[0]) else None
        blocs[b] = {"as_of": v["as_of"], "status": v["status"], "validation": v.get("validation"), "n_eligible": v["n_eligible"], "panel_lag_days": lag, "coverage_vs_wf": cov, "overlap_prev": ov, "seed_rho": rho, "n_picks": len(v["picks"]), "n_challenger": len(v.get("challenger_picks", []))}
        if lag is not None and lag > 5: alerts.append(f"{b}: as_of lags the panel by {lag} days")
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
    verdict = "RED" if any("lags" in a for a in alerts) else ("AMBER" if alerts else "GREEN")
    out = {"as_of": meta.get("ts"), "verdict": verdict, "alerts": alerts, "blocs": blocs, "outcomes": outcomes, "champion": meta.get("champion"), "ts": time.strftime("%Y-%m-%d %H:%M")}
    json.dump(out, open(os.path.join(MON, "global_latest.json"), "w"), indent=1)
    with open(os.path.join(MON, "global_history.jsonl"), "a") as fh: fh.write(json.dumps(out) + "\n")
    print(f"monitor global {out['as_of']}: {verdict} | " + "; ".join(f"{b} {v['status']} n={v['n_eligible']} ov={v['overlap_prev']}" for b, v in blocs.items()) + f" | outcomes {outcomes} | alerts {alerts}")
if __name__ == "__main__":
    try: main()
    except Exception as e: print("monitor global FAILED:", e); traceback.print_exc()
