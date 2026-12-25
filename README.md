# Swing Excess-Return Ranker (M-022)

Ranks liquid stocks by their predicted 21-session return in excess of their own market's equal-weight universe, to shortlist a
10-name swing list held about a month. The US list is rated FIT WITH CONDITIONS as one input beside a 12-1 momentum ranking (never as
an autopilot book). Outside the US the model only orders stocks inside each market; no list has been issued there since 2026-12-25.

## What is on the site

- Model Hub entry **M-022**: <https://markets.digantdc.com/#mrm/M-022> — the card (`MODEL_CARD.json`), the validation rating and
  conditions, lift bands, calibration, the book backtest, the live US list and the per-market status of the non-US blocs.
- The page is compiled by the model-risk-platform engine (`pipeline/engine_models.py`) from `MODEL_CARD.json` and the files named in
  its `panels`; both daily jobs re-run that engine when they finish. Nothing here trades.

## What was measured (walk-forward, out of sample)

All figures below are from the clean refits of December 2026. The figures published before (+1.05 points per entry in the US, +1.10 in
India, +1.05 in Korea) were too high: the share price was split-adjusted, so old rows held later splits, and seven US inputs were blank
only for companies that later died.

**US (weekly cohorts, annual refits, out of sample 2016 to August 2025).**
- Serving fit `xgb_A86` (XGBoost regressor on 86 within-date ranks of price, volume and regime features): rank correlation
  **+0.017 [−0.004, +0.037]**, positive in 8 of 10 years.
- Production selection (top 10 by score/ATR, one per sector): **+0.29 points per entry [−0.40, +0.95]** over the average stock: not proven.
- As a book: 7.8% a year, Sharpe 0.31, 7.2 points a year behind SPY. Against a plain 12-1 momentum list −0.91 points per entry
  [−2.28, +0.41]. The registered tests S1 to S4 are not met.

**21 other markets (out of sample 2019 to August 2025, survivor-only universes).**
- Serving fit `G_pooled_noP` (one booster on 85 ranks, 22 markets pooled): rank correlation **+0.041 [+0.023, +0.058]**, unhaircut for survivorship.
- Lists: **none**. India (+0.66 points per entry) and Korea (+0.68) fall below the registered +0.80 on the clean run, with each of three seeds.
- Order only: Canada, France, India, Italy, Korea, Switzerland. Not fit: Germany, Hong Kong, Japan, UK, Singapore, Netherlands, Spain,
  Sweden; China, Taiwan and Australia carry a signal but no approved use. Denmark, Finland, Norway and Poland are not measurable.

Change memos: `docs/CHG_M-022_2026-12-23_clean_inputs.md` (US) and `docs/CHG_M-022_2026-12-23_nonus_price.md` (other markets).

Independent validation: `docs/VAL_M-022_v1.md` (US, 2026-09-09) and `docs/VAL_M-022_v2.md` (v2 + global, 2026-09-17). Development:
`docs/DEV_M-022_v1.md`, `docs/DEV_M-022_v2.md`; change memo `docs/CHG_M-022_2026-09-17.md`; the rule an outside vendor would have to
meet, `docs/BENCHMARK_PROTOCOL.md`; the global report `results/global/GLOBAL_REPORT.md`.

### Open High findings (details in the card and the VAL documents)

- V-01 the champion-selection rule was written after the results were seen (re-stated, not pre-registered)
- V-02 none of the 30 configurations passes S1 and S2 together
- V-03 S4 (deflated Sharpe, PBO) was missing from the gate record
- V-04 the champion does not beat the best single-feature benchmark (12-1 momentum)
- V-05 "beats its universe, the universe lagged SPY" does not hold across the decade (2016–20 vs 2021–26 split)
- V-06 the US universe is close to survivor-only across the whole test decade
- F-V3-01 survivorship is not measurable with the pre-registered estimators; every non-US figure is an unhaircut upper bound
- F-V3-12 the global gates never require beating a free benchmark
- F-V3-15 the production rule (score/ATR, one per sector) loses to top-10 by raw score in 18 of 18 markets

### Pre-registered challenger for the next increment (SPEC §4.4, not applied to v2)

Rule challenger **R-raw** (top-10 by raw score, one per sector) and **R-raw-u** (unconstrained) against the production rule R-ra
(score/ATR, one per sector). Evidence: the identical walk-forward folds (`sel.top10` in `results/walkforward_global.json`) and the
settled outcomes of the rules logged side by side since 2026-09-17 (`challenger_picks`, and `u26` since 2026-12-25, in
`results/global/picks_log.jsonl`) over at least two quarters. Swap only if the paired per-date excess has a CI above zero and turnover
is not worse by more than 10 points, per market, decided at the next validation cycle.

## Architecture

```
code/         dataset builders, walk-forward harnesses, lanes (F2 audit, B2 book, C2 calibration), scorers, monitors, run_*.sh jobs
data/         not in git: data/panel.parquet (symlink to the M-021 panel) and the built datasets — see DATA_MANIFEST.md
results/      walk-forward results, backtests, calibration, dataset metadata, daily scores and picks logs, monitoring
validation/   independent validation evidence + validation/v3_code (re-implementation); wf_preds/ and global_preds/ not in git
docs/         development and validation documents, change memo, benchmark protocol, dated notes
models/       fitted boosters (not in git; refit by the scorers)
launchd/      plist templates for the scheduled jobs
probe/        the feasibility probe (SPEC §2)
MODEL_CARD.json   platform card (schema v3) read by model-risk-platform
SPEC.md, PROJECT_STATE.md   the pre-registered protocol and the running log
```

Flow: `code/` builds `data/` from the TradingView-built panels → the walk-forward writes `results/` and `validation/wf_preds/` →
champion selection and `finalize_m022.py` write `results/champion.json` and `MODEL_CARD.json` → the daily jobs score, log picks and
monitor:

| job (launchd label) | time (SGT) | script | does |
|---|---|---|---|
| `com.digant.m022.daily` | 09:40, 11:40 | `code/run_daily_m022.sh` | rebuild the US datasets, score the last session, `monitor_m022.py`, refresh the platform feed |
| `com.digant.m022.global` | 10:05, 12:05 | `code/run_global_daily.sh` | build the last 30 sessions of the 21 market datasets (~4 GB peak), score each market's last complete session, `monitor_global.py` |
| `com.digant.m022.global.refit` | Sun 02:30 | `code/run_global_refit.sh` | full ten-year rebuild of the 21 market datasets + the global set (~13 GB peak, hence at night), refit the boosters; scores nothing |

## Replicate in 9 steps

Needs Python 3.13 and three sibling checkouts that hold the inputs (or env vars pointing at them): the cockpit
(`sp500-dashboard`, TradingView-built daily panels), M-001 (`growth-model`, repaired US panel + SEC data) and M-021
(`swing-odds-model`, whose `data/panel.parquet` this repo links to). No IBKR connection and no paid data are needed.

1. Environment
   ```sh
   python3.13 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
   export COCKPIT_DIR=../sp500-dashboard GROWTH_MODEL_DIR=../growth-model   # these are the defaults when unset
   ```
2. Inputs (see `DATA_MANIFEST.md` for each file, its producer and as-of date): build the cockpit panels with its own pipeline, then
   `ln -s ../../swing-odds-model/data/panel.parquet data/panel.parquet` and `python3 code/pull_indices.py` (index closes).
3. US dataset: `python3 code/build_dataset_m022.py && python3 code/build_blocks_m022.py` → `data/dataset_a.parquet`, `data/dataset_m022.parquet`.
4. US walk-forward: `python3 code/wf_m022.py <configs>` with the configuration list in `code/run_wf.sh` (hours; writes
   `results/walkforward_m022.json` and `validation/wf_preds/`). Optional lanes: `code/f2_run.sh`, `code/b2_run.sh <configs>`, `code/run_calib.sh`.
5. Champion and card: `python3 code/pick_champion.py --write` then `python3 code/finalize_m022.py xgb_A` (writes `results/champion.json`,
   `MODEL_CARD.json`, and scores today).
6. US scoring and monitoring: `python3 code/score_m022.py && python3 code/monitor_m022.py`.
7. Global: `MARKET=<name> python3 code/build_dataset_mkt.py` for each of the 21 markets (`code/run_mkt_build.sh` does all) →
   `python3 code/build_global.py` → `python3 code/wf_global.py <configs>` (list in `code/run_global_wf.sh`) →
   `python3 code/pick_champion_global.py --write` → `python3 code/score_global.py --refit` → `python3 code/monitor_global.py`.
   Publication per market follows `results/global/validation_status.json` (the independent rating).
8. Schedule: install the templates in `launchd/` (the `sed` + `launchctl bootstrap` lines are at the top of each file).
9. Refresh the data manifest: `python3 code/make_data_manifest.py`.

## Data sources and licensing

Daily bars, index closes and FX come from TradingView (the cockpit's websocket history seed plus its nightly scanner patch); 8-K
events, XBRL facts and Form 4 filings come from SEC EDGAR through M-001. No Yahoo data. Raw panels and built datasets are not
redistributed (TradingView terms, and several GB); only derived results, scores and validation evidence are in git.

## Model index

| ID | card | validation (2026-09-17) |
|---|---|---|
| M-022 | `MODEL_CARD.json` | US ranked list FIT WITH CONDITIONS; US book NOT FIT; non-US NOT FIT as a bloc system: an order inside each market, no list |

## Status and known gaps

- Research only: the US list is an input beside a momentum list, never a book; the open conditions are in the card.
- Non-US universes are today's listings (no delistings): absolute returns are biased up; only relative ranking is claimed.
- Global monitor freshness is counted in panel sessions since 2026-09-24 (the old calendar-day rule false-alarmed on Japan's
  holidays); the same note records sessions missing from the cockpit panel in September 2026 —
  `docs/NOTE_2026-09-24_global_monitor.md`.
- The weekly booster refit is tied to Monday runs and is skipped when Monday's panel has not advanced (it was on 2026-09-21).
- Git history was rewritten on 2026-09-24, before the first push, to drop a 77 MB panel cache and local paths; commit hashes cited
  in documents written before that date are mapped in `docs/COMMIT_MAP.md`.
