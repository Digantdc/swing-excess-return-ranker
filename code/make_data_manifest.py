#!/usr/bin/env python3
"""Regenerate DATA_MANIFEST.md: one row per data file (or file family) the M-022 pipeline needs or produces — path, what it is,
rows/size, as_of, producer command, source, and whether it is in git. Reads parquet footers only (row counts, date statistics), so it
is cheap to run.   python3 code/make_data_manifest.py   (COCKPIT_DIR / GROWTH_MODEL_DIR as in the pipeline; missing inputs are listed as such)"""
import glob, json, os, subprocess, time
import pyarrow.parquet as pq
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PARENT = os.path.dirname(ROOT)
COCKPIT = os.environ.get("COCKPIT_DIR", os.path.join(PARENT, "sp500-dashboard")); GROWTH = os.environ.get("GROWTH_MODEL_DIR", os.path.join(PARENT, "growth-model"))
TRACKED = set(subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split())
TV = "TradingView"; SEC = "SEC EDGAR"; DER = "derived (this repo)"
# (label shown, glob relative to its base, base, what, producer, source)
ROWS = [
 ("Inputs — outside this repo (never in git)", None),
 ("$COCKPIT_DIR/data/ohlcv.parquet", COCKPIT, "data/ohlcv.parquet", "daily OHLCV, 22 markets, split-adjusted, local currency; history seeded over the TradingView websocket, leading edge upserted from the scanner (current bar only)", "cockpit `pipeline/seed_history.py` + `pipeline/fetch_today_tv.py`", TV),
 ("$COCKPIT_DIR/data/universe.csv", COCKPIT, "data/universe.csv", "symbol, name, sector, region, lists (ETF flag)", "cockpit pipeline", TV),
 ("$COCKPIT_DIR/data/benchmarks.parquet", COCKPIT, "data/benchmarks.parquet", "benchmark closes (SPY for the US monitor and the B2 book)", "cockpit `pipeline/fetch_today_tv.py`", TV),
 ("$COCKPIT_DIR/data/fx_series.parquet", COCKPIT, "data/fx_series.parquet", "currency per USD, point-in-time from 2020-02-25 (USD floors only, never features)", "cockpit pipeline", TV),
 ("data/panel.parquet (symlink)", ROOT, "data/panel.parquet", "US deep daily panel incl. recovered delistings; symlink to ../swing-odds-model/data/panel.parquet", "M-021 daily job (09:05 SGT) from the M-001 repaired panel + cockpit bars", TV),
 ("$GROWTH_MODEL_DIR/data/ohlcv_repaired.parquet", GROWTH, "data/ohlcv_repaired.parquet", "M-001 repaired deep US panel (fallback source when data/panel.parquet is absent)", "growth-model (M-001) pipeline", TV),
 ("$GROWTH_MODEL_DIR/data/edgar_8k_events.parquet", GROWTH, "data/edgar_8k_events.parquet", "8-K items with acceptance timestamps (events block E)", "growth-model pipeline", SEC),
 ("$GROWTH_MODEL_DIR/data/sec_facts_wide.parquet", GROWTH, "data/sec_facts_wide.parquet", "XBRL company facts (block F)", "growth-model pipeline", SEC),
 ("$GROWTH_MODEL_DIR/data/insider_trans.parquet", GROWTH, "data/insider_trans.parquet", "Form 4 insider transactions (bench_insider)", "growth-model pipeline", SEC),
 ("data/mkt/indices.parquet", ROOT, "data/mkt/indices.parquet", "headline index close per market (idx_r_5d / idx_r_21d features)", "`python3 code/pull_indices.py`", TV),
 ("Built datasets and model files (not in git — rebuild with the producer)", None),
 ("data/dataset_a.parquet", ROOT, "data/dataset_a.parquet", "US block A (94 price/volume/regime ranks) + labels y10/y21/y42 excess, close-entry variants, MFE/MAE 21; weekly cohorts 2003→, daily from 2025-09", "`python3 code/build_dataset_m022.py`", DER),
 ("data/dataset_m022.parquet", ROOT, "data/dataset_m022.parquet", "block A + events E + XBRL F + structure X (the walk-forward input)", "`python3 code/build_blocks_m022.py`", DER),
 ("data/*_smoke.parquet", ROOT, "data/*_smoke.parquet", "smoke-size variants of the two US datasets", "`SMOKE=1` + the two builders", DER),
 ("data/mkt/dataset_<market>.parquet", ROOT, "data/mkt/dataset_*.parquet", "per-market block A_g (86 ranks) + labels, 21 non-US markets", "`MARKET=<name> python3 code/build_dataset_mkt.py`", DER),
 ("data/dataset_global.parquet", ROOT, "data/dataset_global.parquet", "22 markets pooled, ranks within (market, date)", "`python3 code/build_global.py`", DER),
 ("validation/wf_preds/*.parquet", ROOT, "validation/wf_preds/*.parquet", "US walk-forward out-of-sample predictions, one file per configuration", "`code/wf_m022.py`, `code/wf_m022_v2.py`", DER),
 ("validation/global_preds/*.parquet", ROOT, "validation/global_preds/*.parquet", "global walk-forward out-of-sample predictions per configuration", "`code/wf_global.py`", DER),
 ("models/*.ubj, models/*.joblib", ROOT, "models/*.ubj|models/*.joblib", "fitted boosters: global G_pooled × 3 seeds, US final meta", "`code/score_global.py --refit` (weekly), `code/score_m022.py`", DER),
 ("state/b2_cache/panel_mat.npz", ROOT, "state/b2_cache/panel_mat.npz", "B2 book cache (O/H/L/C matrices); removed from git history 2026-09-24", "`code/b2_lib.py` (first B2 run)", DER),
 ("Results and evidence in git", None),
 ("results/walkforward_m022.json", ROOT, "results/walkforward_m022.json", "30-configuration US walk-forward: IC, top-10, gates, per fold", "`code/run_wf.sh`, `code/run_wf2.sh` (code/wf_m022.py)", DER),
 ("results/walkforward_m022_v2.json, wf2_train_*.json, US_V2_REPORT.md", ROOT, "results/walkforward_m022_v2.json|results/wf2_train_*.json|results/US_V2_REPORT.md", "v2 US challengers (SPEC §4.1) — no swap", "`code/run_wf_v2.sh`", DER),
 ("results/walkforward_global.json", ROOT, "results/walkforward_global.json", "18-configuration global walk-forward, OOS 2019–2025", "`code/run_global_wf.sh` (code/wf_global.py)", DER),
 ("results/champion.json, results/global/champion.json", ROOT, "results/champion.json|results/global/champion.json", "champions by the selection rules (US xgb_A, global G_pooled)", "`code/pick_champion.py`, `code/pick_champion_global.py --write`", DER),
 ("results/backtest_m022_*.json, b2_daily_*.parquet, b2_grid_*.csv, BACKTEST_M022.md", ROOT, "results/backtest_m022_*.json|results/b2_daily_*.parquet|results/b2_grid_*.csv|results/BACKTEST_M022.md", "B2 tranche-book backtests: daily book/SPY/EW returns, parameter grids, report", "`code/b2_run.sh` (code/b2_book.py, code/b2_report.py)", DER),
 ("results/lift_bands_*.json", ROOT, "results/lift_bands_*.json", "lift by rank bin per configuration", "`code/c2_calib_pbo.py`", DER),
 ("results/calibration_m022.json, pbo_m022.json, CALIBRATION_M022.md", ROOT, "results/calibration_m022.json|results/pbo_m022.json|results/CALIBRATION_M022.md", "calibration and CSCV PBO", "`code/run_calib.sh`", DER),
 ("results/feature_audit_m022.json, FEATURE_AUDIT_M022.md", ROOT, "results/feature_audit_m022.json|results/FEATURE_AUDIT_M022.md", "F2 feature audit", "`code/f2_run.sh`, `code/f2_report.py`", DER),
 ("results/*dataset*meta*.json, feature dictionaries", ROOT, "results/dataset_*meta*.json|results/mkt/*.json|results/global/dataset_global_meta.json|results/feature_dictionary.json", "builder metadata (rows, dates, features, code hash) — US, 21 markets, global", "the dataset builders", DER),
 ("results/scores_today.csv, scores_meta.json, picks_log.json", ROOT, "results/scores_today.csv|results/scores_meta.json|results/picks_log.json", "US daily shadow scores and the picks log", "`code/run_daily_m022.sh` (09:40/11:40 SGT)", DER),
 ("results/global/scores_latest.csv, picks_latest.json, picks_log.jsonl, scores_meta.json", ROOT, "results/global/scores_latest.csv|results/global/picks_latest.json|results/global/picks_log.jsonl|results/global/scores_meta.json", "non-US daily shadow scores and per-bloc lists (India, Korea publish)", "`code/run_global_daily.sh` (10:05/12:05 SGT)", DER),
 ("results/global/validation_status.json, GLOBAL_REPORT.md", ROOT, "results/global/validation_status.json|results/global/GLOBAL_REPORT.md", "published per-market ratings; global walk-forward report", "validation lane V3b; `code/docs_global.py`", DER),
 ("results/monitoring/*", ROOT, "results/monitoring/*", "live monitors: latest/global_latest verdicts, histories, previous scores", "`code/monitor_m022.py`, `code/monitor_global.py` (end of each daily job)", DER),
 ("results/trial_ledger.jsonl, results/global/trial_ledger.jsonl", ROOT, "results/trial_ledger.jsonl|results/global/trial_ledger.jsonl", "every configuration ever run (multiple-testing ledger)", "the walk-forward harnesses", DER),
 ("results/wf_smoke.json, results/global/wf_smoke.json", ROOT, "results/wf_smoke.json|results/global/wf_smoke.json", "smoke walk-forwards (few configurations, 30 trees) run before the full walk-forwards", "`code/run_global_smoke.sh`; wf_m022.py with QUICK=1", DER),
 ("probe/*", ROOT, "probe/*.json|probe/*.md|probe/*.py", "feasibility probe (SPEC §2) and its audit", "`python3 probe/m022_probe.py`, `probe/m022_audit.py`", DER),
 ("validation/*.json + validation/v3_code/*.py", ROOT, "validation/*.json|validation/v3_code/*.py", "independent validation evidence (V2: observations, synthesis, v2_*; V3/V3b: v3_*, v3b_*) and its re-implementation code", "validation lanes (`code/v2_*.py`, `validation/v3_code/*.py`)", DER),
]
def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024 or u == "GB": return f"{n:.0f} {u}" if u == "B" else f"{n:.1f} {u}"
        n /= 1024
def pq_info(p):
    try:
        f = pq.ParquetFile(p); md = f.metadata; rows = md.num_rows; names = f.schema_arrow.names; col = next((c for c in ("date", "fdate") if c in names), None); mx = None
        if col is not None:
            i = names.index(col)
            for g in range(md.num_row_groups):
                st = md.row_group(g).column(i).statistics
                if st is not None and st.has_min_max: mx = max(mx, st.max) if mx is not None else st.max
        return rows, (str(mx)[:10] if mx is not None else None)
    except Exception: return None, None
def json_asof(p):
    try: d = json.load(open(p))
    except Exception: return None
    if isinstance(d, dict):
        for k in ("as_of", "last_fdate", "built", "ts", "date"):
            v = d.get(k)
            if isinstance(v, str) and v[:2] == "20": return v[:10]
    return None
out = ["# DATA_MANIFEST — M-022 Swing Excess-Return Ranker", "",
       f"Generated {time.strftime('%Y-%m-%d %H:%M')} by `python3 code/make_data_manifest.py`. Market data is TradingView-sourced (licensed for personal use,",
       "not redistributed): raw panels and built datasets stay out of git and are rebuilt with the producer commands below (see README, Replicate).",
       "`$COCKPIT_DIR` defaults to `../sp500-dashboard`, `$GROWTH_MODEL_DIR` to `../growth-model`. as_of = newest date in the file (parquet footer",
       "statistics) or its as_of/built field; for file families the newest file's modification date.", ""]
for r in ROWS:
    if r[1] is None: out += ([""] if out[-1] else []) + [f"## {r[0]}", "", "| path | what | rows / size | as_of | producer | source | in git |", "|---|---|---|---|---|---|---|"]; continue
    label, base, pat, what, prod, src = r
    files = sorted({f for q in pat.split("|") for f in glob.glob(os.path.join(base, q))})
    rel = [os.path.relpath(f, ROOT) for f in files]
    ing = "yes" if rel and all(x in TRACKED for x in rel) else ("partly" if any(x in TRACKED for x in rel) else "no")
    if not files: out.append(f"| {label} | {what} | missing here | – | {prod} | {src} | no |"); continue
    size = sum(os.path.getsize(f) for f in files)
    if len(files) == 1:
        f = files[0]; rows, asof = (pq_info(f) if f.endswith(".parquet") else (None, None))
        if rows is None and f.endswith(".csv"): rows = max(sum(1 for _ in open(f, encoding="utf-8", errors="ignore")) - 1, 0)
        if asof is None and f.endswith(".json"): asof = json_asof(f)
        asof = asof or time.strftime("%Y-%m-%d", time.localtime(os.path.getmtime(f)))
        rs = f"{rows:,} rows · {human(size)}" if rows is not None else human(size)
    else:
        rs = f"{len(files)} files · {human(size)}"; asof = time.strftime("%Y-%m-%d", time.localtime(max(os.path.getmtime(f) for f in (([f for f in files if not f.endswith(".py")]) or files))))
    out.append(f"| {label} | {what} | {rs} | {asof} | {prod} | {src} | {ing} |")
    if out[-2].startswith("|---"): pass
out.append("")
open(os.path.join(ROOT, "DATA_MANIFEST.md"), "w").write("\n".join(out) + "\n"); print(f"DATA_MANIFEST.md: {sum(1 for l in out if l.startswith('| ') and not l.startswith('| path'))} rows")
