#!/usr/bin/env python3
"""Apply the PRE-REGISTERED global champion rule (SPEC §4.2) to results/walkforward_global.json and print the ranking + per-market status.
Candidates (parsimony order for ties within 0.005): G_ridge_pooled, G_transfer_US, G_pooled, G_pooled_exUS, G_pooled_hl4, G_pooled_mkcat, G_pooled_noP.
Since 2026-12-23 a configuration that reads a look-ahead input (wf_global.LOOKAHEAD: the split-adjusted price level) stays on the record but cannot be champion,
as candidate or as a market's own challenger. Only G_pooled_noP is free of it.
Champion = highest pooled non-US IC with CI > 0. Per-market challengers G_pm_<m> replace the champion for that market only if their IC beats
the champion's by >= 0.01 with a paired month-block CI > 0 (paired on the same (market, date) ICs from the saved predictions).
--write stores results/global/champion.json"""
import json, os, sys, numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); wf = json.load(open(os.path.join(ROOT, "results", "walkforward_global.json")))
sys.path.insert(0, os.path.join(ROOT, "code")); import wf_global as G
ORDER = ["G_ridge_pooled", "G_transfer_US", "G_pooled", "G_pooled_exUS", "G_pooled_hl4", "G_pooled_mkcat", "G_pooled_noP"]
clean = lambda n: not set(G.LOOKAHEAD) & set(G.configs()[n].get("feats", G.FEATS))
rows = []
for n in ORDER:
    if n not in wf: continue
    p = wf[n]["pooled"]["pooled"]; rows.append((n, p["ic_mean_nonus"], p["ic_ci_nonus"], p.get("lists_excess_nonus_mean_pct")))
print(f"{'config':18s} {'nonUS IC':>9s} {'CI':>20s} {'lists ex%':>9s}")
for r in rows: print(f"{r[0]:18s} {r[1]:+9.4f} [{r[2][0]:+.4f}, {r[2][1]:+.4f}] {r[3] if r[3] is None else round(r[3], 2)!s:>9s}{'' if clean(r[0]) else '  not eligible: reads a look-ahead input'}")
elig = [r for r in rows if r[2] and r[2][0] > 0 and clean(r[0])]
if not elig: print("\nno candidate has a non-US IC CI above zero -> no global champion (all markets NOT FIT / SIGNAL-ONLY by the transfer benchmark only)"); champ = None
else:
    best = max(elig, key=lambda r: r[1]); ties = [r for r in elig if best[1] - r[1] < 0.005]; ties.sort(key=lambda r: ORDER.index(r[0])); champ = ties[0][0]
    print(f"\nCHAMPION by the pre-registered rule: {champ} (ties within 0.005: {[t[0] for t in ties]})")
out = {"champion": champ, "per_market_override": {}, "status": {}}
own = [n for n in wf if n.startswith("G_pm_") and clean(n)]
if champ and own:
    d = G.load(); base = pd.read_parquet(os.path.join(G.PRED_DIR, f"{champ}.parquet"))
    ev = d[["fdate", "market", "symbol", "y21", "floored", "daily"]].rename(columns={"y21": "y"})
    ev = ev[ev.floored & (ev.daily == 0) & (ev.fdate < G.ACCEPT)]
    b = ev.merge(base, on=["fdate", "market", "symbol"]); icb = G.group_ic(b.rename(columns={"pred": "pred"}))
    for n in own:
        mk = wf[n]["config"]["train_markets"][0]; c = pd.read_parquet(os.path.join(G.PRED_DIR, f"{n}.parquet"))
        cc = ev.merge(c, on=["fdate", "market", "symbol"]); icc = G.group_ic(cc)
        j = icb[icb.market == mk].merge(icc, on=["market", "fdate"], suffixes=("_b", "_c")); diff = (j.ic_c - j.ic_b); diff.index = j.fdate
        ci = G.boot(diff); win = bool(diff.mean() >= 0.01 and ci[0] > 0)
        print(f"  {n:16s} vs champion on {mk}: IC diff {diff.mean():+.4f} CI [{ci[0]:+.4f}, {ci[1]:+.4f}] -> {'REPLACES for this market' if win else 'no'}")
        if win: out["per_market_override"][mk] = n
if champ:
    for mk, g in wf[champ]["gates"].items():
        src = out["per_market_override"].get(mk, champ); out["status"][mk] = dict(wf[src]["gates"].get(mk, g), source=src)
    print("\nstatus by market:"); [print(f"  {mk:12s} {v['status']:14s} S1g {int(v['S1g'])} S2g {int(v['S2g'])} S5g {int(v['S5g'])} names/date {v['names_per_date_median'] if v['names_per_date_median'] is None else round(v['names_per_date_median'])} ({v['source']})") for mk, v in sorted(out["status"].items())]
if "--write" in sys.argv: json.dump(out, open(os.path.join(ROOT, "results", "global", "champion.json"), "w"), indent=1); print("written results/global/champion.json")
