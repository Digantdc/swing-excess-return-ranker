#!/usr/bin/env python3
"""Apply the champion rule (results/champion.json champion_rule) — NOT pre-registered: it was written after the walk-forward results were
seen and drops S1's 0.03 threshold (validation V-01 / condition C1) to results/walkforward_m022.json and print the ranking.
Eligible: label y21 configs (the horizon variants are sensitivities), IC CI lower bound > 0 and IC > 0 in >= 7/10 years.
Champion: highest pooled floored top10_ra_sector mean excess; differences < 0.3pp resolved by parsimony (fewer features, linear before trees)."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); wf = json.load(open(os.path.join(ROOT, "results", "walkforward_m022.json")))
rows = []
for n, r in wf.items():
    s = r["pooled"]["screen"]; ra = r["pooled"]["sel"]["top10_ra_sector"]; g = r["gates"]
    elig = r["label"] == "y21" and s["ic_ci"][0] > 0 and g["S1_ic_years_pos"] >= 7 and r["config"].get("kind") not in ("bench", "random", "rule")
    rows.append((n, r["label"], r["n_feats"], r["config"].get("kind"), s["ic_mean"], s["ic_ci"][0], g["S1_ic_years_pos"], ra["excess_mean_pct"], ra["excess_ci_pct"][0], ra["vs_spy_pct"], ra["years_vs_spy_pos"], g["S2_excess"], g["S3_book"], g["S5_accept_same_sign"], elig))
rows.sort(key=lambda x: (-x[14], -x[7]))
print(f"{'config':24s} {'lab':6s} {'nf':>4s} {'kind':8s} {'IC':>8s} {'IC_lo':>8s} {'yrs':>3s} {'ra_ex%':>7s} {'ci_lo':>6s} {'vsSPY%':>7s} {'yrs':>3s} S2 S3 S5 elig")
for x in rows: print(f"{x[0]:24s} {x[1]:6s} {x[2]:4d} {str(x[3]):8s} {x[4]:+8.4f} {x[5]:+8.4f} {x[6]:3d} {x[7]:+7.2f} {x[8]:+6.2f} {x[9]:+7.2f} {x[10]:3d} {int(x[11])} {int(x[12])} {int(x[13])} {int(x[14])}")
el = [x for x in rows if x[14]]
if el:
    best = el[0]; ties = [x for x in el if best[7] - x[7] < 0.3]
    ties.sort(key=lambda x: (0 if x[3] == "ridge" else 1, x[2])); champ = ties[0]
    print(f"\nCHAMPION by the after-the-fact rule (V-01/C1; not pre-registered): {champ[0]} (ra excess {champ[7]:+.2f}%; ties within 0.3pp: {[t[0] for t in ties]})")
    if "--write" in sys.argv: open(os.path.join(ROOT, "state", "CHAMPION"), "w").write(champ[0])
else: print("\nno configuration meets the eligibility conditions")
