"""Earnings 8-K dates for panel names that later died (condition C6e, 2026-12-16). The EDGAR pull keys events by today's ticker, so a
delisted name had none; results/cik_map_dying.json (code/c6_attrition.py) gives its CIK. Dates are kept between its first and last real bar."""
import json, os
import numpy as np, pandas as pd


def earn_dates_dying(root):
    root = os.path.abspath(root); p = os.path.join(root, "results", "cik_map_dying.json")
    if not os.path.exists(p): return {}
    m = json.load(open(p)); gm = os.path.join(os.path.dirname(root), "growth-model", "data", "edgar_8k_events.parquet")
    ev = pd.read_parquet(gm, columns=["cik", "form", "items", "accepted"], filters=[("cik", "in", sorted({v["cik"] for v in m.values()}))])
    ev = ev[ev.form.str.startswith("8-K") & ev["items"].astype(str).str.contains("2.02")]
    ev["acc"] = pd.to_datetime(ev.accepted, utc=True).dt.tz_convert("America/New_York").dt.normalize().dt.tz_localize(None)
    by = {int(c): np.sort(g.acc.unique()).astype("datetime64[ns]") for c, g in ev.groupby("cik")}; out = {}
    for s, v in m.items():
        e = by.get(v["cik"])
        if e is None: continue
        e = e[(e >= np.datetime64(v["first"])) & (e <= np.datetime64(v["last"]))]
        if len(e): out[s] = e
    return out
