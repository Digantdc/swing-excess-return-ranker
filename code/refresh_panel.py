#!/usr/bin/env python3
"""Production dependency: maintain M-021's own price panel data/panel.parquet = the M-001 repaired deep panel
(split-adjusted TradingView bars incl. recovered delistings) extended with the dashboard's nightly bars after
each symbol's last date. A session whose US symbol count is below 90% of the trailing-20 median is refused
(the 2026-07-16 thin-session defect). Idempotent; run before build_dataset.py in the daily job.

Jump guard (rewritten 2026-12-17). A first new bar more than 40% from the panel's last close used to skip the symbol
without ever moving that reference, so one genuine >40% move or one split re-seed of the store froze the symbol for
good: 51 US names on 2026-12-17, frozen since 09-25..12-15 (KOD +178%, LQDA -57%; SNDK 8:1, EMBJ 4:1 re-seeds).
A trip is now judged against the store over their last common dates on or before the panel's last bar (the test
the cockpit's pipeline/bar_repair.py uses against TradingView):
  same      store == panel (median panel/store within 2%)       -> append: the store confirms the move
  rescaled  store == panel / k, k constant (a split re-seed)     -> divide the symbol's panel prices by k, scale its
            volume to the store's (x k for a split), then append
  mismatch  ratio not constant, or < 3 agreeing common dates     -> skip, logged with the reason
A `same` trip on a symbol awaiting a store repair is HELD (skipped, logged, never appended), so the store's error is
not baked into the panel: data/run_state/bar_repair_plan.json lists it with a pending action or as a mismatch, or
code/panel_holds.json names it (CTVA: the store's unadjusted 2026-10-01 spin-off). A hold releases itself once the
store is repaired, because the trip then reads `rescaled`. If a hold source cannot be read, every `same` trip is
held that run. Each run writes results/monitoring/panel_refresh.json (appended, rescaled, held, with reasons).

  python3 code/refresh_panel.py                                          # the daily job
  python3 code/refresh_panel.py --panel /scratch/panel.parquet --status /scratch/s.json   # a scratch copy
"""
import argparse, json, os, sys, time
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT)
COCKPIT = os.environ.get("COCKPIT_DIR", os.path.join(TV, "sp500-dashboard"))
SRC = os.path.join(os.environ.get("GROWTH_MODEL_DIR", os.path.join(TV, "growth-model")), "data", "ohlcv_repaired.parquet")
DASH = os.path.join(COCKPIT, "data", "ohlcv.parquet")
PLAN = os.path.join(COCKPIT, "data", "run_state", "bar_repair_plan.json")
OUT = os.path.join(ROOT, "data", "panel.parquet")          # a symlink into swing-odds-model/data
HOLDS = os.path.join(ROOT, "code", "panel_holds.json")
STATUS = os.path.join(ROOT, "results", "monitoring", "panel_refresh.json")
COLS = ["symbol", "date", "open", "high", "low", "close", "volume"]
PX = ["open", "high", "low", "close"]
JUMP = 0.40        # first new bar vs the panel's last close
OVERLAP = 10       # common dates compared: the latest on or before the panel's last bar
TOL_LEVEL = 0.02   # |median(panel/store) - 1| within this = same price scale
TOL_PRINT = 0.005  # a date this far off the median ratio is a bad print
MAX_BAD = 3        # bad prints tolerated among the compared dates
MIN_COMMON = 3     # agreeing common dates needed before judging
TOL_VOL = 0.05     # store/panel volume ratio this close to k (split) or to 1 (price-only adjustment)
ALL = "*"          # holds key: hold every `same` trip (a hold source could not be read)


def judge(p, s, upto):
    """('same' | 'rescaled' | 'mismatch', k, vol_factor, n_common, n_bad) for one symbol. p, s = the panel's and the
    store's rows (date, close, volume); k = median panel close / store close over the last OVERLAP common dates on or
    before `upto`; vol_factor = what the panel's volume is multiplied by to match the store's."""
    p = p.drop_duplicates("date", keep="last").set_index("date")
    s = s.drop_duplicates("date", keep="last").set_index("date")
    common = p.index.intersection(s.index)
    common = common[common <= upto].sort_values()[-OVERLAP:]
    r = p.close.reindex(common).to_numpy(float) / s.close.reindex(common).to_numpy(float)
    ok = np.isfinite(r) & (r > 0)
    r, common = r[ok], common[ok]
    if not len(r):
        return "mismatch", None, None, 0, 0
    k = float(np.median(r))
    n_bad = int((np.abs(r / k - 1) > TOL_PRINT).sum())
    if len(r) - n_bad < MIN_COMMON or n_bad > MAX_BAD:
        return "mismatch", k, None, int(len(r)), n_bad
    if abs(k - 1) <= TOL_LEVEL:
        return "same", k, 1.0, int(len(r)), n_bad
    v = s.volume.reindex(common).to_numpy(float) / p.volume.reindex(common).to_numpy(float)
    v = v[np.isfinite(v) & (v > 0)]
    kv = float(np.median(v)) if len(v) else k
    near = min((k, 1.0), key=lambda c: abs(np.log(kv / c)))     # a split scales volume by k; a price-only fix by 1
    vf = near if abs(kv / near - 1) <= TOL_VOL else kv
    return "rescaled", k, vf, int(len(r)), n_bad


def load_holds(holds_path, plan_path):
    """{symbol: reason} for symbols awaiting a store repair: code/panel_holds.json plus the bar_repair plan's pending
    actions and mismatches. A plan written by --apply has been carried out, so it holds nothing; a missing plan holds
    nothing. An unreadable source returns {ALL: why} as well, so no `same` trip is appended on a guess."""
    out = {}
    try:
        with open(holds_path) as f:
            for s, v in (json.load(f).get("holds") or {}).items():
                out[s] = str(v.get("reason", "") if isinstance(v, dict) else v) or "listed in panel_holds.json"
    except (OSError, ValueError, AttributeError) as e:
        out[ALL] = f"hold list {os.path.basename(holds_path)} unreadable ({type(e).__name__})"
    if not os.path.exists(plan_path):
        return out
    try:
        with open(plan_path) as f:
            plan = json.load(f)
        if plan.get("mode") != "apply":
            day = str(plan.get("generated_at", ""))[:10]
            for s, v in (plan.get("symbols") or {}).items():
                act, cls = v.get("action"), v.get("class")
                if (act and act != "none") or cls == "mismatch":
                    out.setdefault(s, f"bar_repair plan {day}: {act or 'none'} ({cls}, ratio {v.get('ratio')}) awaits the owner")
    except (OSError, ValueError, AttributeError) as e:
        out.setdefault(ALL, f"bar_repair plan unreadable ({type(e).__name__})")
    return out


def refresh(panel, dash, holds, jump=JUMP):
    """(the extended panel, or None when there is nothing to write; record). panel, dash: frames with COLS, dash
    already restricted to the panel's symbols and cleared of thin sessions. Rescales `panel` in place."""
    rec = {"new_bars": 0, "new_symbols": 0, "trips": 0, "same": [], "rescaled": [], "held": []}
    last = panel.groupby("symbol").date.max()
    new = dash.merge(last.rename("last"), left_on="symbol", right_index=True)
    new = new[new.date > new["last"]].drop(columns="last")
    if not len(new):
        return None, rec
    first = new.sort_values("date").groupby("symbol").first()
    prev = panel.sort_values("date").groupby("symbol").close.last().reindex(first.index)
    move = first.close / prev - 1
    trips = list(first.index[move.abs() > jump])
    rec["trips"] = len(trips)
    skip, kmap, vmap = set(), {}, {}
    if trips:
        sp = panel.loc[panel.symbol.isin(trips), ["symbol", "date", "close", "volume"]]
        ss = dash.loc[dash.symbol.isin(trips), ["symbol", "date", "close", "volume"]]
        gp, gs = dict(tuple(sp.groupby("symbol"))), dict(tuple(ss.groupby("symbol")))
        for sym in trips:
            cls, k, vf, n, n_bad = judge(gp[sym], gs[sym], last[sym])
            info = {"symbol": sym, "panel_last": str(last[sym].date()), "first_new": str(first.loc[sym, "date"].date()),
                    "jump": round(float(move[sym]), 4), "class": cls, "k": None if k is None else round(k, 6),
                    "n_common": n, "bad_prints": n_bad}
            if cls == "rescaled":
                kmap[sym], vmap[sym] = k, vf
                info.update(vol_factor=round(vf, 6), jump_after=round(float(first.close[sym] * k / prev[sym] - 1), 4))
                rec["rescaled"].append(info)
            elif cls == "same" and sym not in holds and ALL not in holds:
                rec["same"].append(info)
            else:
                info["reason"] = (holds.get(sym) or holds.get(ALL)) if cls == "same" else (
                    f"store and panel disagree over {n} common dates (median panel/store {k}, {n_bad} off): inspect")
                rec["held"].append(info); skip.add(sym)
    if kmap:
        m = panel.symbol.isin(list(kmap))
        kk = panel.loc[m, "symbol"].map(kmap).astype(float)
        panel.loc[m, PX] = panel.loc[m, PX].div(kk, axis=0)
        panel.loc[m, "volume"] = panel.loc[m, "volume"] * panel.loc[m, "symbol"].map(vmap).astype(float)
    new = new[~new.symbol.isin(skip)]
    rec["new_bars"], rec["new_symbols"] = int(len(new)), int(new.symbol.nunique())
    if not len(new) and not kmap:
        return None, rec
    out = pd.concat([panel, new], ignore_index=True).drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])
    if len(out) < len(panel):
        raise SystemExit(f"refusing to write: the panel would shrink ({len(panel):,} -> {len(out):,} rows)")
    return out, rec


def write_atomic(df, path):
    """Temp file + rename beside the REAL file: data/panel.parquet is a symlink into swing-odds-model/data, and a
    rename over the link itself would replace it with a regular file (and leave swing-odds-model's copy stale)."""
    real = os.path.realpath(path); tmp = real + ".tmp"
    df.to_parquet(tmp, index=False)
    os.replace(tmp, real)


def report(rec):
    if rec["trips"]:
        print(f"guard (first new bar >{JUMP:.0%} from the panel's last close): {rec['trips']} trips -> "
              f"{len(rec['same'])} appended (store agrees), {len(rec['rescaled'])} rescaled, {len(rec['held'])} held")
    if rec["same"]:
        print("  appended, store-confirmed moves:", ", ".join(f"{i['symbol']} {i['jump']:+.0%}" for i in rec["same"]))
    for i in rec["rescaled"]:
        print(f"  RESCALED {i['symbol']}: panel prices / {i['k']:.6g}, volume x {i['vol_factor']:.6g} "
              f"({i['n_common']} common dates; frozen since {i['panel_last']}; move after rescale {i['jump_after']:+.1%})")
    for i in rec["held"]:
        print(f"  WARNING held {i['symbol']} (panel ends {i['panel_last']}, jump {i['jump']:+.1%}): {i['reason']}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--panel", default=OUT, help="panel to extend (default data/panel.parquet)")
    ap.add_argument("--store", default=DASH, help="cockpit bar store")
    ap.add_argument("--src", default=SRC, help="seed when the panel does not exist yet")
    ap.add_argument("--plan", default=PLAN, help="cockpit bar_repair plan (pending repairs hold `same` trips)")
    ap.add_argument("--holds", default=HOLDS, help="manual hold list")
    ap.add_argument("--status", default=STATUS, help="run record (JSON)")
    ap.add_argument("--dry-run", action="store_true", help="judge and report; write only the status file")
    a = ap.parse_args(argv)
    t0 = time.time()
    exists = os.path.exists(a.panel)
    panel = pd.read_parquet(a.panel if exists else a.src, columns=COLS)
    dash = pd.read_parquet(a.store, columns=COLS); dash = dash[dash.symbol.isin(panel.symbol.unique())]
    cnt = dash.groupby("date").symbol.nunique().sort_index(); med = cnt.rolling(20, min_periods=5).median()
    thin = cnt[(cnt < 0.9 * med) & (cnt.index > panel.date.max() - pd.Timedelta(days=400))]
    if len(thin):
        print("WARNING thin sessions refused:", [str(d.date()) for d in thin.index]); dash = dash[~dash.date.isin(thin.index)]
    holds = load_holds(a.holds, a.plan)
    out, rec = refresh(panel, dash, holds)
    report(rec)
    if out is not None and not a.dry_run:
        write_atomic(out, a.panel); end = out.date.max()
        extra = f", rescaled {len(rec['rescaled'])} symbols" if rec["rescaled"] else ""
        print(f"appended {rec['new_bars']:,} bars for {rec['new_symbols']} symbols{extra}; panel now ends {end.date()}")
    elif not exists and not a.dry_run:
        write_atomic(panel, a.panel); end = panel.date.max()
        print("panel initialised from the repaired deep panel:", end.date())
    elif out is not None:
        end = out.date.max()
        print(f"dry run: would append {rec['new_bars']:,} bars for {rec['new_symbols']} symbols; panel would end {end.date()}")
    else:
        end = panel.date.max()
        print("panel already current:", end.date())
    rec.update(generated_at=time.strftime("%Y-%m-%dT%H:%M:%S"), dry_run=bool(a.dry_run),
               panel=os.path.relpath(os.path.realpath(a.panel), os.path.dirname(ROOT)),   # relative: a home path stops the backup
               panel_end=str(end.date()), store_end=str(dash.date.max().date()) if len(dash) else None,
               thin_refused=[str(d.date()) for d in thin.index], holds_listed=sorted(holds),
               seconds=round(time.time() - t0, 1))
    try:
        os.makedirs(os.path.dirname(os.path.abspath(a.status)), exist_ok=True)
        tmp = a.status + ".tmp"
        with open(tmp, "w") as f:
            json.dump(rec, f, indent=1)
        os.replace(tmp, a.status)
    except OSError as e:
        print("WARN status not written:", e)
    return 0


if __name__ == "__main__":
    sys.exit(main())
