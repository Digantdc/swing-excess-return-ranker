#!/usr/bin/env python3
"""One-off (C5, REVAL-2 2026-12-16): reference deciles for the M-022 PSI panel from the walk-forward window 2016-2025
(weekly cohorts, eligible = >= $10M/day and close >= $5), raw feature values as the scorer sees them.
Also backfills results/monitoring/scores_archive/ from the git history of results/scores_today.csv (one file per commit,
named by the as_of in results/scores_meta.json of the same commit) so settled-vintage IC starts with the earliest vintages."""
import io, json, os, subprocess
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MON = os.path.join(ROOT, "results", "monitoring")
FEATS = ["atr_pct14", "log_dv20", "rs_1m", "rs_3m", "px_52wh", "px_sma200", "beta_63"]
d = pd.read_parquet(os.path.join(ROOT, "data", "dataset_m022.parquet"), columns=["fdate", "daily", "log_price"] + FEATS)
d = d[(d.daily == 0) & (d.fdate >= "2016-01-01") & (d.fdate < "2025-09-01") & (d.log_dv20 >= np.log(1e7)) & (d.log_price >= np.log(5))]
ref = {"window": "2016-01-01..2025-08-31 weekly cohorts, eligible rows", "rows": int(len(d)), "edges": {f: [float(x) for x in np.nanquantile(d[f].astype("float64"), np.linspace(0.1, 0.9, 9))] for f in FEATS}}
json.dump(ref, open(os.path.join(MON, "psi_reference.json"), "w"), indent=1); print("reference rows", len(d))
arc = os.path.join(MON, "scores_archive"); os.makedirs(arc, exist_ok=True); n = 0
for h in subprocess.run(["git", "-C", ROOT, "log", "--format=%h", "--", "results/scores_today.csv"], capture_output=True, text=True).stdout.split():
    try:
        meta = json.loads(subprocess.run(["git", "-C", ROOT, "show", f"{h}:results/scores_meta.json"], capture_output=True, text=True).stdout)
        sc = pd.read_csv(io.StringIO(subprocess.run(["git", "-C", ROOT, "show", f"{h}:results/scores_today.csv"], capture_output=True, text=True).stdout))
    except Exception as e: print("skip", h, e); continue
    p = os.path.join(arc, f"{meta['as_of']}.parquet")
    if meta.get("quick") or os.path.exists(p) or "score" not in sc or "eligible" not in sc: continue
    sc[["symbol", "score", "atr_pct14", "eligible"]].to_parquet(p, index=False); n += 1
print("backfilled", n, sorted(os.listdir(arc)))
