#!/usr/bin/env python3
"""C6a/C6b (docs/prereg/C6_2026-12-16.md): true attrition of the floored US universe vs what the panel lets die, and a
CIK -> symbol map for delisted names rebuilt from files on disk (EDGAR Form 25 register + TradingView delisted store).
Writes results/c6_attrition.json. Read-only on every source."""
import json, os, re, time
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GM = os.path.join(os.path.dirname(ROOT), "growth-model", "data")
log = lambda m: print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
CUT = pd.Timestamp("2026-06-01"); FLOOR = 1e7

import pyarrow.parquet as pq
px = pq.read_table(os.path.join(ROOT, "data", "panel.parquet"), columns=["symbol", "date", "volume"], read_dictionary=["symbol"]).to_pandas()
last_real = px[px.volume > 0].groupby("symbol", observed=True).date.max(); first = px.groupby("symbol", observed=True).date.min(); last_real.index = last_real.index.astype(str); first.index = first.index.astype(str); psyms = set(last_real.index)
del px; log(f"panel symbols {len(psyms)}; dying (last real bar < {CUT.date()}): {(last_real < CUT).sum()}")
base = lambda s: re.split(r"[~.]", s)[0]

ds = pd.read_parquet(os.path.join(ROOT, "data", "dataset_m022.parquet"), columns=["fdate", "symbol", "daily", "log_dv20", "log_price", "earn_covered"])
ds = ds[(ds.daily == 0) & (ds.fdate >= "2016-01-01") & (ds.fdate < "2026-01-01") & (ds.log_dv20 >= np.log(FLOOR)) & (ds.log_price >= np.log(5))]
ds["yr"] = ds.fdate.dt.year; ds["lr"] = ds.symbol.map(last_real)
by_year = {}
for y, g in ds.groupby("yr"):
    names = g.symbol.unique(); lr = last_real.reindex(names)
    by_year[int(y)] = {"floored_names": int(len(names)), "panel_deaths_in_year": int(((lr.dt.year == y) & (lr < CUT)).sum())}
    by_year[int(y)]["panel_attrition_pct"] = round(100 * by_year[int(y)]["panel_deaths_in_year"] / len(names), 2)

reg = pd.read_csv(os.path.join(GM, "delist_register.csv")); reg["filed"] = pd.to_datetime(reg.filed, errors="coerce"); reg = reg[(reg.filed >= "2016-01-01") & (reg.filed < "2026-01-01")]
reg["common"] = reg.security.fillna("").str.contains("Common|Ordinary|Class A|Shares", case=False) & ~reg.security.fillna("").str.contains("Warrant|Right|Unit|Preferred|Note|Debenture|Depositary", case=False)
dl = pd.read_parquet(os.path.join(GM, "ohlcv_delisted.parquet"), columns=["symbol", "date", "close", "volume", "tv_symbol", "cik", "delist_date"])
dl["dv"] = dl.close * dl.volume
dl = dl.sort_values(["symbol", "date"]); dl["dv20"] = dl.groupby("symbol").dv.transform(lambda s: s.rolling(20, min_periods=10).median())
tail = dl.groupby("symbol").tail(252).groupby("symbol").agg(cik=("cik", "first"), dv20_med=("dv20", "median"), tv=("tv_symbol", "first"), last=("date", "max"))
tail["floor_ok"] = tail.dv20_med >= FLOOR
tail["in_panel"] = [s in psyms or (isinstance(t, str) and t.split(":")[-1] in psyms) for s, t in zip(tail.index, tail.tv)]
rec_ciks = set(pd.to_numeric(tail.cik, errors="coerce").dropna().astype(int))
reg["recovered_tv"] = reg.cik.isin(rec_ciks)
floor_ciks = set(pd.to_numeric(tail[tail.floor_ok].cik, errors="coerce").dropna().astype(int)); reg["floor_ok"] = reg.cik.isin(floor_ciks)
panel_ciks = set(pd.to_numeric(tail[tail.in_panel].cik, errors="coerce").dropna().astype(int)); reg["in_panel"] = reg.cik.isin(panel_ciks)
reg["yr"] = reg.filed.dt.year
for y, g in reg[reg.common].groupby("yr"):
    r = by_year.setdefault(int(y), {}); n = len(g); rec = int(g.recovered_tv.sum()); fl = int(g.floor_ok.sum())
    share = fl / rec if rec else np.nan
    r.update({"register_delistings_common": int(n), "recovered_tv": rec, "recovered_floor_eligible": fl, "in_panel": int(g.in_panel.sum()),
              "true_floored_attrition_lower_pct": round(100 * fl / r["floored_names"], 2) if r.get("floored_names") else None,
              "true_floored_attrition_upper_pct": round(100 * n * share / r["floored_names"], 2) if r.get("floored_names") and rec else None})
tot = {k: int(sum(v.get(k, 0) or 0 for v in by_year.values())) for k in ("register_delistings_common", "recovered_tv", "recovered_floor_eligible", "in_panel", "panel_deaths_in_year")}
fl_names = ds.symbol.nunique(); died = int(((last_real.reindex(ds.symbol.unique()) < CUT)).sum())
summary = {"floored_names_2016_25": int(fl_names), "floored_names_that_die_in_panel": died, "share_die_pct": round(100 * died / fl_names, 2),
           "mean_annual_panel_attrition_pct": round(float(np.mean([v["panel_attrition_pct"] for v in by_year.values() if "panel_attrition_pct" in v])), 2),
           "mean_annual_true_attrition_lower_pct": round(float(np.nanmean([v.get("true_floored_attrition_lower_pct") or np.nan for v in by_year.values()])), 2),
           "mean_annual_true_attrition_upper_pct": round(float(np.nanmean([v.get("true_floored_attrition_upper_pct") or np.nan for v in by_year.values()])), 2), **tot}

# ---------------- C6b CIK map for delisted names
ev = pd.read_parquet(os.path.join(GM, "edgar_8k_events.parquet"), columns=["cik", "symbol", "items", "accepted"])
ev = ev[ev["items"].fillna("").astype(str).str.contains("2.02")].copy(); ev["acc"] = pd.to_datetime(ev.accepted, utc=True, errors="coerce").dt.tz_localize(None)
old_syms = set(ev.symbol.dropna())
dying = [s for s in psyms if last_real[s] < CUT and first[s] < last_real[s]]
m1 = {s: int(c) for s, c in zip(tail.index, pd.to_numeric(tail.cik, errors="coerce")) if np.isfinite(c)}
m1.update({t.split(":")[-1]: int(c) for t, c in zip(tail.tv, pd.to_numeric(tail.cik, errors="coerce")) if isinstance(t, str) and np.isfinite(c)})
regm = reg.dropna(subset=["ticker"]).sort_values("filed")
m2 = {}
for t, c, f in zip(regm.ticker, regm.cik, regm.filed): m2.setdefault(str(t).upper(), []).append((int(c), f))
ev_by_cik = {c: np.sort(g.acc.dropna().values) for c, g in ev.groupby("cik")}
def new_cik(s):
    if s in m1: return m1[s], "tv_store"
    for c, f in m2.get(base(s).upper(), []):
        if abs((f - last_real[s]).days) <= 120: return c, "register"     # ticker re-use guard: Form 25 within 120 days of the last real bar
    return None, None
rows = []
for s in dying:
    c, src = new_cik(s); acc = ev_by_cik.get(c, np.array([], "datetime64[ns]")) if c else np.array([], "datetime64[ns]")
    live = acc[(acc >= np.datetime64(first[s])) & (acc <= np.datetime64(last_real[s]))]
    rows.append({"symbol": s, "old_covered": s in old_syms, "cik": c, "src": src, "new_covered": bool(len(live) > 0) or (s in old_syms)})
r = pd.DataFrame(rows)
surv = [s for s in psyms if last_real[s] >= CUT]
cmap = {"dying_panel_names": int(len(r)), "old_map_covered": int(r.old_covered.sum()), "old_share_pct": round(100 * r.old_covered.mean(), 1),
        "cik_found": int(r.cik.notna().sum()), "cik_src": r.src.value_counts().to_dict(), "new_map_covered": int(r.new_covered.sum()), "new_share_pct": round(100 * r.new_covered.mean(), 1),
        "survivor_names": len(surv), "survivor_old_share_pct": round(100 * np.mean([s in old_syms for s in surv]), 1),
        "dataset_earn_covered_rate_dying_vs_surv": [float(ds[ds.lr < CUT].earn_covered.mean()), float(ds[ds.lr >= CUT].earn_covered.mean())]}
json.dump({x["symbol"]: {"cik": int(x["cik"]), "first": str(pd.Timestamp(first[x["symbol"]]).date()), "last": str(pd.Timestamp(last_real[x["symbol"]]).date())} for x in rows if x["cik"]},
          open(os.path.join(ROOT, "results", "cik_map_dying.json"), "w"), indent=0)      # C6e: used by build_dataset_m022.py and retrain_q_m022.py
out = {"prereg": "docs/prereg/C6_2026-12-16.md", "ts": time.strftime("%Y-%m-%d %H:%M"), "summary": summary, "by_year": by_year, "cik_map": cmap,
       "notes": ["true attrition lower = register delistings recovered in the TradingView store whose median $ volume in the last 252 sessions was >= $10M, over the floored names of that year; upper = all register common-stock delistings x the floor-eligible share of the recovered",
                 "register = EDGAR Form 25 filings 2016-2025 (NYSE/NASDAQ), common/ordinary shares only"]}
json.dump(out, open(os.path.join(ROOT, "results", "c6_attrition.json"), "w"), indent=1, default=str); log(json.dumps(summary)); log(json.dumps(cmap))
