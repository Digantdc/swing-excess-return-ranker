# LANE V3 — independent validation of M-022 v2 (SPEC §4.3, G5). Owner: the Lane V3 agent. Independent code, separate session.
Stated uses to rate: (U1) US ranked candidate list — does the v1 rating (FIT WITH CONDITIONS as one input; NOT FIT as a book) still
hold after the v2 challengers? (U2) per-bloc SHADOW candidate lists for the non-US markets (relative ranking quality only).
## Part 1 — US (start now). Inputs: SPEC.md §4.1, results/US_V2_REPORT.md, results/walkforward_m022_v2.json, validation/wf_preds/*.parquet
(fdate, symbol, pred), data/dataset_m022.parquet (load only: fdate, symbol, sector, daily, y21, r_o1_c21, spy_ret_21, atr_pct14, beta_63, log_dv20, mae_21, r_12_1).
V3-1 replicate with your OWN code (do not import code/wf_m022_v2.py; reading it for definitions is fine): pooled per-date IC and the
production-rule excess (top-10 by pred/ATR14, one per sector, log_dv20 >= ln 1e7) for xgb_A, ens_5, xgb_A_hl4, xgb_A_3seed; the paired
month-block bootstrap CIs vs xgb_A; tolerance ±0.001 IC / ±0.10pp excess; explain every difference.
V3-2 test Lane U's mechanism claim: rank-scale scores divided by ATR degenerate into a low-volatility sort (median ATR of the ens_5 list
vs xgb_A's; IC invariance under monotone transforms). V3-3 recompute S3h (SPY + overlay per tranche: spy + (raw − β63 clipped [0,3] × spy)
− 0.25% − 0.05%) and the daily-era turnover; confirm or refute the FAIL. V3-4 governance: were the swap rules applied as written?
## Part 2 — global (wait for state/GLOBAL_WF_DONE; poll with `sleep 300`). Inputs: SPEC.md §4.2, results/walkforward_global.json,
results/global/champion.json (run `python3 code/pick_champion_global.py --write` yourself if it is missing), validation/global_preds/<config>.parquet
(fdate, market, symbol, pred), data/dataset_global.parquet (load only what you need; 6.9M rows), data/mkt/dataset_<market>.parquet, the raw
panel sp500-dashboard/data/ohlcv.parquet, sp500-dashboard/data/universe.csv, results/mkt/*_meta.json, code/build_dataset_mkt.py (definitions).
V3-5 replicate the champion's per-market IC and production-rule excess (floor USD 5M/day, close >= USD 1, top-10 by pred/ATR one per sector)
for China, Japan, Germany, UK, India with independent code; tolerance as above. V3-6 V-S1(b) survivorship (SPEC §4.2): on the champion's US
predictions restrict the test rows to symbols in today's universe.csv (region US) and recompute IC + production excess; report survivors − all
as the inflation estimate and apply it as a haircut band to every non-US headline. V3-7 point-in-time/leakage: for 40 random (market, symbol,
fdate) rows recompute r_21d, atr_pct14, log_dv20 and the label r_o1_c21 = close[t+21]/open[t+1] − 1 from the raw panel using bars <= fdate
(features) and > fdate (label); confirm y21 means ≈ 0 within (market, fdate); a within-(market,date) label-shuffle placebo must give IC ≈ 0.
V3-8 FX floor sensitivity: share of non-US rows whose eligibility flips under ±20% shocks to the pre-2020 carried-back FX rate; V3-9 sanity
of the index benchmarks (price indices, no dividends) and the Europe-bloc composition rule in code/score_global.py; V3-10 per-market
sample sufficiency (dates × names) and the S1g/S2g gate logic in code/wf_global.py vs SPEC wording.
## Deliverables: docs/VAL_M-022_v2.md (template: lanes, findings with severity/owner/due date, rating per use U1/U2 and per bloc:
FIT / FIT WITH CONDITIONS / NOT FIT, reliance and limitations, as-performed record), validation/v2_observations.json, ≤ 12 progress lines
below. Commit with "M-022 v2 Lane V3:". Rules: memory <= 5 GB; never modify results/, data/, code/ (write only under docs/, validation/, state/);
report negative results plainly; a metric you cannot compute is "Not measurable" with the reason, never Pass.
## Progress
- 06:44 V3-1 PASS EXACT: own code reproduces all 10 configs (max |dIC| 7e-18, |dExcess| 0.0000pp); paired CIs, turnover,
  S3h bit-identical; derived preds rebuilt from members, max diff 0.0; decisions stable across 5 bootstrap seeds
- 06:45 V3-2 CONFIRMED+: rank-transforming xgb_A's OWN preds (IC identical) costs -1.17pp [-2.16,-0.26] — BIGGER than
  ens_5's -0.99pp, so the score scale is the whole effect; post-hoc re-scale of ens_5 = +1.08% [+0.34,+1.81]
- 06:47 V3-3 S3h FAIL replicated and UNDERSTATED: ex-2020 +0.11%, 2021-25 -0.16%; robust to 5 seeds
- 06:49 V3-4 governance PASS: SPEC §4.1 committed 05:09 vs first retrain 05:51; §4.1/§4.2 untouched; 9 pred files, 0 post-hoc
- 06:52 V3-6 HIGH: V-S1(b) UNDERPOWERED (ref view 98.9% survivor rows; only 1.13% of pond rows can move). Estimate
  +0.10pp [-0.14,+0.32]; panel's own dying cohort scales to ~1-2.6pp. V-S1(a) NOT built -> haircut = Not measurable
- 06:59 V3-7 PASS: 42 rows x 7 markets re-derived from the raw panel (max rel diff 4e-05); y21 mean 2.7e-08 on 14,872 cells
- 07:05 V3-8/9/10: HIGH DK/FI/NO/PL have 0% IC-usable dates, 9 of 11 EU markets can never reach COVERED;
  MED XETR:DAX is TOTAL-RETURN vs price-only bars; FX carry-back flips 11.2%/7.1% of pre-2020 rows
- 07:10 added anchors: benchmark ladder (China reversal IC +0.082 = 7x the US; benchmark list economics NEGATIVE outside
  the US) -> F-V3-12 HIGH gates never require beating a benchmark; universe vs index (Korea 2.05x, HK 4.22x) -> F-V3-13
- 07:30 committed b33f888 + 6853851: docs/VAL_M-022_v2.md (Part 1 complete, §3.7 pending), validation/v2_observations.json,
  14 findings (4 High). U1 FIT WITH CONDITIONS unchanged; U2 NOT FIT beyond SHADOW
- WAITING on state/GLOBAL_WF_DONE (job gated 08:00 SGT, ~5h). v3_global_repl.py written + smoke-tested (placebo -0.002 vs +0.053)
