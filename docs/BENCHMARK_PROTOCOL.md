# M-022 — protocol for comparing swing-selection models (Fable vs other vendors)
Purpose: score any model that emits a daily or weekly ranking of US stocks on exactly the footing M-022 is scored on, so that
differences are differences in the model, not in the test.

## 1. Task
Each formation date (every 5th US session 2016-01 → 2025-08, plus every session 2025-09 → 2026-07), rank the eligible universe
(US common stocks, ≥ $10M/day 20-day median dollar volume, ≥ $5, ≥ 6 months listed, ex-ETF; ~2,300 names) using only information
available at that session's close. The model may be trained on anything dated ≤ the fold cutoff (1 Jan of the OOS year minus 90
calendar days) — no data from the OOS year or later may touch the model (parameters, hyper-parameters, feature selection, thresholds).

## 2. Outcome
`y21` = 21-session return from the NEXT session's open, minus the same-date cross-sectional mean (excess over the equal-weight
eligible universe). Also reported: raw return vs SPY over the same window; 10- and 42-session variants.

## 3. Metrics (all on floored rows; month-block bootstrap CIs, 400 draws; per year and pooled)
1. Per-date Spearman rank IC of the model's score against `y21`: mean, CI, ICIR, share of dates > 0, years > 0 (of 10).
2. Decile spread (top decile minus bottom decile mean `y21`).
3. Selection economics for four fixed selections (no model-specific tuning): top-10 unconstrained; top-10 by score/ATR14 one-per-sector
   (the production rule); top-10 with ATR ≤ 5%; top-5 by score/ATR: mean and median excess, share negative, 5th percentile, vs SPY raw
   and beta-adjusted, years vs SPY > 0, tranche-book annualised net return (0.25% round trip) and tranche Sharpe vs SPY, and the
   disaster-stop variant (exit at −3×ATR).
4. Acceptance window (2025-09 → 2026-07), scored once, reported beside the walk-forward.
5. Multiple-testing: the vendor states the number of configurations tried (M); the best statistic is deflated by √(2 ln M) standard errors.

## 4. Benchmark ladder (already run, identical folds)
random · ATR% · 1-month reversal · 12-1 momentum · residual momentum · earnings-reaction (EAR) · earnings surprise (SUE) ·
insider net buying · 21-day overnight return · the M-011 momentum rule · SPY buy-and-hold · equal-weight universe.
A vendor model must beat the best single-feature benchmark on the production selection with a CI above it to claim value.

## 5. Submission format
CSV `fdate,symbol,score` for every formation date × eligible symbol (missing = not ranked); the scorer (`code/wf_m022.py`,
function `evaluate`) computes everything else. Vendors do not receive the labels; they receive the panel and the formation dates.

## 6. Disclosures required of every entrant
Data sources and their point-in-time treatment · survivorship handling (this panel: delistings recovered 2016→ only) ·
training window · number of configurations tried · seeds · whether any threshold or selection rule was set after seeing OOS data.

## 7. Incumbent result (2026-09-09, after independent validation)
The M-022 champion (`xgb_A`) does **not** clear §4 against the single-feature ladder: champion minus 12-1 momentum on the
production selection = −0.25pp per entry, CI [−1.77, +1.11]; −6.5pp/yr at book level. Book vs SPY 2016–2020 +12.6pp/yr,
2021–2026 −14.6pp/yr. Any entrant is scored on exactly this footing; the incumbent's own failure is the bar being set honestly.
