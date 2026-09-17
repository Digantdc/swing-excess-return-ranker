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
- Part 1 (V3, 06:44-07:30) DONE: V3-1 replication EXACT (|dIC| 7e-18); V3-2 rank-scale mechanism is the WHOLE effect;
  V3-3 S3h FAIL understated; V3-4 governance PASS; V3-6 V-S1(b) UNDERPOWERED (High); V3-7 PIT PASS; V3-8/9/10 High:
  DK/FI/NO/PL have 0% IC-usable dates, F-V3-12 gates never require beating a benchmark. Commits b33f888, 6853851.
- Part 2 (V3b, after GLOBAL_WF_DONE 09:13) DONE. V3-5 EXACT on all 18 markets: max |dIC| 0.0, |dExcess| 0.00pp, |dCI| 5.7e-07pp, |drows| 0. Champion G_pooled and the
  empty override set re-derived from the SPEC rule; China's override fails the paired CI at 5/5 seeds.
- V3-5b S2g: rule-bound in 8 markets (raw-score top-10 passes S2g in 8 vs 3) -> F-V3-15 High; GENUINE in China
  (top-side capture 0.23, D10 +0.67 of a +2.93pp spread; low-vol sort = 86% of its IC) -> F-V3-17 Med.
- V3-9b Europe bloc F-V3-14 High: published list +0.26% CI [-0.36,+0.87], 0/11 markets pass S2g, 43% of names from
  NOT FIT or unrated markets, positive 3/7 years; LIVE list published 09:21 (5/10 names NOT FIT/unrated). V3-7b PIT PASS KR/HK/TW; placebo +0.0005 vs +0.0461. Gates match
  the developer exactly; S5g + S1g year leg deviate from SPEC wording (F-V3-16 Med). Haircut still Not measurable.
- Ratings: U1 FIT WITH CONDITIONS (unchanged); U2 NOT FIT as a bloc system — India/Korea + 6 ranking-only markets
  FIT WITH CONDITIONS, Hong Kong + Germany NOT FIT (free momentum wins), Europe NOT FIT. Report + 18 findings (5 High).
