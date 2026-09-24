# DATA_MANIFEST — M-022 Swing Excess-Return Ranker

Generated 2026-09-24 22:08 by `python3 code/make_data_manifest.py`. Market data is TradingView-sourced (licensed for personal use,
not redistributed): raw panels and built datasets stay out of git and are rebuilt with the producer commands below (see README, Replicate).
`$COCKPIT_DIR` defaults to `../sp500-dashboard`, `$GROWTH_MODEL_DIR` to `../growth-model`. as_of = newest date in the file (parquet footer
statistics) or its as_of/built field; for file families the newest file's modification date.

## Inputs — outside this repo (never in git)

| path | what | rows / size | as_of | producer | source | in git |
|---|---|---|---|---|---|---|
| $COCKPIT_DIR/data/ohlcv.parquet | daily OHLCV, 22 markets, split-adjusted, local currency; history seeded over the TradingView websocket, leading edge upserted from the scanner (current bar only) | 34,873,906 rows · 725.6 MB | 2026-09-24 | cockpit `pipeline/seed_history.py` + `pipeline/fetch_today_tv.py` | TradingView | no |
| $COCKPIT_DIR/data/universe.csv | symbol, name, sector, region, lists (ETF flag) | 16,541 rows · 1.5 MB | 2026-09-24 | cockpit pipeline | TradingView | no |
| $COCKPIT_DIR/data/benchmarks.parquet | benchmark closes (SPY for the US monitor and the B2 book) | 38,043 rows · 1.6 MB | 2026-09-23 | cockpit `pipeline/fetch_today_tv.py` | TradingView | no |
| $COCKPIT_DIR/data/fx_series.parquet | currency per USD, point-in-time from 2020-02-25 (USD floors only, never features) | 44,550 rows · 359.4 KB | 2026-09-24 | cockpit pipeline | TradingView | no |
| data/panel.parquet (symlink) | US deep daily panel incl. recovered delistings; symlink to ../swing-odds-model/data/panel.parquet | 14,714,705 rows · 306.4 MB | 2026-09-23 | M-021 daily job (09:05 SGT) from the M-001 repaired panel + cockpit bars | TradingView | no |
| $GROWTH_MODEL_DIR/data/ohlcv_repaired.parquet | M-001 repaired deep US panel (fallback source when data/panel.parquet is absent) | 14,677,973 rows · 304.9 MB | 2026-09-04 | growth-model (M-001) pipeline | TradingView | no |
| $GROWTH_MODEL_DIR/data/edgar_8k_events.parquet | 8-K items with acceptance timestamps (events block E) | 1,021,927 rows · 10.1 MB | 2026-09-05 | growth-model pipeline | SEC EDGAR | no |
| $GROWTH_MODEL_DIR/data/sec_facts_wide.parquet | XBRL company facts (block F) | 12,655,983 rows · 69.8 MB | 2026-09-05 | growth-model pipeline | SEC EDGAR | no |
| $GROWTH_MODEL_DIR/data/insider_trans.parquet | Form 4 insider transactions (bench_insider) | 614,712 rows · 7.7 MB | 2026-09-05 | growth-model pipeline | SEC EDGAR | no |
| data/mkt/indices.parquet | headline index close per market (idx_r_5d / idx_r_21d features) | 58,433 rows · 489.7 KB | 2026-09-16 | `python3 code/pull_indices.py` | TradingView | no |

## Built datasets and model files (not in git — rebuild with the producer)

| path | what | rows / size | as_of | producer | source | in git |
|---|---|---|---|---|---|---|
| data/dataset_a.parquet | US block A (94 price/volume/regime ranks) + labels y10/y21/y42 excess, close-entry variants, MFE/MAE 21; weekly cohorts 2003→, daily from 2025-09 | 2,578,896 rows · 923.8 MB | 2026-09-23 | `python3 code/build_dataset_m022.py` | derived (this repo) | no |
| data/dataset_m022.parquet | block A + events E + XBRL F + structure X (the walk-forward input) | 2,578,896 rows · 1.0 GB | 2026-09-23 | `python3 code/build_blocks_m022.py` | derived (this repo) | no |
| data/*_smoke.parquet | smoke-size variants of the two US datasets | 2 files · 152.1 MB | 2026-09-09 | `SMOKE=1` + the two builders | derived (this repo) | no |
| data/mkt/dataset_<market>.parquet | per-market block A_g (86 ranks) + labels, 21 non-US markets | 21 files · 1.6 GB | 2026-09-24 | `MARKET=<name> python3 code/build_dataset_mkt.py` | derived (this repo) | no |
| data/dataset_global.parquet | 22 markets pooled, ranks within (market, date) | 6,949,494 rows · 2.1 GB | 2026-09-24 | `python3 code/build_global.py` | derived (this repo) | no |
| validation/wf_preds/*.parquet | US walk-forward out-of-sample predictions, one file per configuration | 39 files · 347.4 MB | 2026-09-17 | `code/wf_m022.py`, `code/wf_m022_v2.py` | derived (this repo) | no |
| validation/global_preds/*.parquet | global walk-forward out-of-sample predictions per configuration | 18 files · 332.2 MB | 2026-09-17 | `code/wf_global.py` | derived (this repo) | no |
| models/*.ubj, models/*.joblib | fitted boosters: global G_pooled × 3 seeds, US final meta | 4 files · 2.4 MB | 2026-09-24 | `code/score_global.py --refit` (weekly), `code/score_m022.py` | derived (this repo) | no |
| state/b2_cache/panel_mat.npz | B2 book cache (O/H/L/C matrices); removed from git history 2026-09-24 | 76.1 MB | 2026-09-09 | `code/b2_lib.py` (first B2 run) | derived (this repo) | no |

## Results and evidence in git

| path | what | rows / size | as_of | producer | source | in git |
|---|---|---|---|---|---|---|
| results/walkforward_m022.json | 30-configuration US walk-forward: IC, top-10, gates, per fold | 1.5 MB | 2026-09-09 | `code/run_wf.sh`, `code/run_wf2.sh` (code/wf_m022.py) | derived (this repo) | yes |
| results/walkforward_m022_v2.json, wf2_train_*.json, US_V2_REPORT.md | v2 US challengers (SPEC §4.1) — no swap | 7 files · 224.4 KB | 2026-09-17 | `code/run_wf_v2.sh` | derived (this repo) | yes |
| results/walkforward_global.json | 18-configuration global walk-forward, OOS 2019–2025 | 5.3 MB | 2026-09-17 | `code/run_global_wf.sh` (code/wf_global.py) | derived (this repo) | yes |
| results/champion.json, results/global/champion.json | champions by the selection rules (US xgb_A, global G_pooled) | 2 files · 8.7 KB | 2026-09-17 | `code/pick_champion.py`, `code/pick_champion_global.py --write` | derived (this repo) | yes |
| results/backtest_m022_*.json, b2_daily_*.parquet, b2_grid_*.csv, BACKTEST_M022.md | B2 tranche-book backtests: daily book/SPY/EW returns, parameter grids, report | 66 files · 6.6 MB | 2026-09-09 | `code/b2_run.sh` (code/b2_book.py, code/b2_report.py) | derived (this repo) | yes |
| results/lift_bands_*.json | lift by rank bin per configuration | 30 files · 62.5 KB | 2026-09-09 | `code/c2_calib_pbo.py` | derived (this repo) | yes |
| results/calibration_m022.json, pbo_m022.json, CALIBRATION_M022.md | calibration and CSCV PBO | 3 files · 206.7 KB | 2026-09-09 | `code/run_calib.sh` | derived (this repo) | yes |
| results/feature_audit_m022.json, FEATURE_AUDIT_M022.md | F2 feature audit | 2 files · 261.2 KB | 2026-09-09 | `code/f2_run.sh`, `code/f2_report.py` | derived (this repo) | yes |
| results/*dataset*meta*.json, feature dictionaries | builder metadata (rows, dates, features, code hash) — US, 21 markets, global | 28 files · 117.2 KB | 2026-09-24 | the dataset builders | derived (this repo) | yes |
| results/scores_today.csv, scores_meta.json, picks_log.json | US daily shadow scores and the picks log | 3 files · 1.9 MB | 2026-09-24 | `code/run_daily_m022.sh` (09:40/11:40 SGT) | derived (this repo) | yes |
| results/global/scores_latest.csv, picks_latest.json, picks_log.jsonl, scores_meta.json | non-US daily shadow scores and per-bloc lists (India, Korea publish) | 4 files · 4.2 MB | 2026-09-24 | `code/run_global_daily.sh` (10:05/12:05 SGT) | derived (this repo) | yes |
| results/global/validation_status.json, GLOBAL_REPORT.md | published per-market ratings; global walk-forward report | 2 files · 16.8 KB | 2026-09-17 | validation lane V3b; `code/docs_global.py` | derived (this repo) | yes |
| results/monitoring/* | live monitors: latest/global_latest verdicts, histories, previous scores | 7 files · 154.4 KB | 2026-09-24 | `code/monitor_m022.py`, `code/monitor_global.py` (end of each daily job) | derived (this repo) | yes |
| results/trial_ledger.jsonl, results/global/trial_ledger.jsonl | every configuration ever run (multiple-testing ledger) | 2 files · 19.2 KB | 2026-09-17 | the walk-forward harnesses | derived (this repo) | yes |
| results/wf_smoke.json, results/global/wf_smoke.json | smoke walk-forwards (few configurations, 30 trees) run before the full walk-forwards | 2 files · 729.2 KB | 2026-09-17 | `code/run_global_smoke.sh`; wf_m022.py with QUICK=1 | derived (this repo) | yes |
| probe/* | feasibility probe (SPEC §2) and its audit | 6 files · 70.0 KB | 2026-09-09 | `python3 probe/m022_probe.py`, `probe/m022_audit.py` | derived (this repo) | yes |
| validation/*.json + validation/v3_code/*.py | independent validation evidence (V2: observations, synthesis, v2_*; V3/V3b: v3_*, v3b_*) and its re-implementation code | 40 files · 1.1 MB | 2026-09-17 | validation lanes (`code/v2_*.py`, `validation/v3_code/*.py`) | derived (this repo) | yes |

