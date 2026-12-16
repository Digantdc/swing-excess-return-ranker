# Model Development Document — Swing Excess-Return Ranker (M-022), version 1

Owner/developer: Digant (built with Claude) · date 2026-09-09 · tier 2 · status: FIT WITH CONDITIONS as a ranked candidate list; NOT FIT as a book; pre-registered S1, S3 and S4 not met (not a validated signal) · champion `xgb_A` · data snapshot `data/panel.parquet` ending 2026-09-08, dataset built 2026-09-09 15:36 (code hash e0fc2a7) · files: `code/build_dataset_m022.py`, `code/build_blocks_m022.py`, `code/wf_m022.py`, `code/score_m022.py`, `code/finalize_m022.py`, lanes `code/f2_*.py`, `code/b2_*.py`, `code/c2_calib_pbo.py`.

## 1–2. Purpose, decision, business need, materiality
**Owner's ask.** Turn M-021 into a high-performing model that picks the top 5–10 stocks for swing trading; I may choose the
holding period, the target (beat SPY if possible), the method, the features, the training period — anything. The result will
be benchmarked against other vendors' models on the same exercise.

**What the evidence forces.** M-021 (independently validated NOT FIT) established three facts that any successor must respect:
(1) a fixed-% take-profit with a volatility-scaled stop is structurally unprofitable at every volatility level — the break-even
hit rate rises with volatility faster than the achievable hit rate (VAL V-01); (2) price/volume features alone carry ~0.01
rank-IC of *direction* at 10 sessions (Lane F "IC dir"; edge-lab AUC 0.505) — the learner is not the constraint, the
information is; (3) the drift that exists accrues from day 2 onward and is still accruing at day 14 (Lane Q §Q4), while day 1
is negative and gap-up opens lose (−0.48pp) — so the horizon should lengthen and the entry should move to the close.

**The model problem, restated.**
| element | statement |
|---|---|
| Decision | Every Friday close (weekly cadence; a daily variant is a sensitivity), choose 10 (report 5 too) US names to enter at the close, hold **21 sessions** as one tranche (four overlapping weekly tranches make the book), exit at the horizon; a disaster stop only (close < entry − 3×ATR14, or −20%); no take-profit cap. |
| Target / label | `y21` = 21-session return from entry, **within-date demeaned** (= excess over the equal-weight universe; rank-equivalent to any market benchmark); reported against SPY. Graded relevance for a rank objective (quintile of y21). |
| Why 21 sessions | Signal-to-noise improves with horizon for cross-sectional signals (PEAD, revisions, reversal, residual momentum peak at 2–8 weeks); trade count falls 5–10× so the 0.25% round trip stops mattering; the measured drift is still accruing at day 14. 10 and 42 sessions are pre-registered sensitivities. |
| Universe | US common stocks ≥ $10M/day, ≥ $5, ≥ 6 months listed, ex-ETF; training on ≥ $2M/day; 2016→ includes recovered delistings, pre-2017 is survivor-only (disclosed; claims restricted to 2016→ where it matters). |
| Information (the change that can matter) | A = M-021's 89 price/volume/regime features (ranks) · **E = events**: earnings-announcement reaction (EAR = 3-day abnormal return around the 8-K item 2.02, abnormal volume, days since), XBRL standardised unexpected earnings (SUE) and revenue growth by *filing* date, FINRA short interest (level, change; 2020→), Form 4 insider net buying, 8-K financing (2.03/3.02) and officer-change (5.02) flags · **F = fundamentals (PIT, XBRL)**: accruals, asset growth, gross-margin trend, shares-outstanding change (buybacks/dilution), cash runway · **X = cross-sectional structure**: industry momentum, residual (idiosyncratic) 6-1 momentum, 52-week-high proximity, overnight-vs-intraday return split, IPO age · **regime as features** (no hard gate). News/sentiment (Alpaca–Benzinga, owner approval) and analyst revisions (paid) are phase 2. |
| Method | Champion class: gradient-boosted trees on within-date ranks — XGBoost regressor on clipped y21 and LambdaMART (rank:ndcg) with graded relevance, 3-seed ensemble; challengers: ridge on ranks, industry-neutralised ranks, a two-stage (stage 1 rank, stage 2 sizing/meta-label). Hyperparameters frozen from M-001/M-021 unless a logged search is run (≤ 20 trials). |
| Execution rules carried from evidence | enter at the close (not the next open); veto a gap-up ≥ 1×ATR at the next open for the daily variant; one name per industry; equal $ weights; no earnings-window exclusion (a PEAD-driven model *wants* post-announcement names — the exclusion is tested, not assumed). |
| Benchmark ladder (identical folds; the vendor comparison uses the same ladder) | random · ATR% · 1-month reversal (−r_21d) · 12-1 momentum · residual momentum · EAR top decile · SUE top decile · insider-buying · the M-011 momentum rule · SPY buy-and-hold · equal-weight universe. |
| Pre-registered success criteria (walk-forward 2016–2025, floored, plus the untouched acceptance window) | S1 pooled rank IC ≥ 0.03 with month-block CI > 0 and IC > 0 in ≥ 7/10 years · S2 floored top-10 mean excess return per entry ≥ +0.8% (≈ +10%/yr gross) with CI > 0 · S3 staggered top-10 book: net return above SPY over 2016–2025 with CI > 0, max drawdown ≤ 1.5× SPY's, positive in ≥ 6/10 years · S4 deflated-Sharpe probability ≥ 0.9 given the trial count; CSCV PBO ≤ 0.3 · S5 same sign in the acceptance window. If S1–S2 pass but S3 fails, the deliverable is a validated *signal* (for the owner's discretionary use) and not a book. |
| Honest expectation (from the literature and this project's priors) | monthly rank IC 0.03–0.05 is a real, sustainable signal for a full ML cross-sectional model; top-decile long-only excess of ~0.5–1%/month gross is typical in small caps and roughly half that above a $10M/day floor; a 10-name book carries large idiosyncratic noise, so year-by-year outperformance of SPY is a coin flip even for a good model. Any vendor claiming daily-horizon "accuracy" above ~53% will be run through this ladder. |

## 3. Data and lineage
2,546,895 name-weeks, 3,268 names, 1,397 cohorts 2003-01-02 → 2026-09-08 (every 5th session; every session from 2025-09-01); 138 features in blocks A (96: price/volume/regime/structure from the TradingView panel) and EF (42: EDGAR 8-K events by acceptance timestamp, XBRL fundamentals by filing date). Coverage of the EF block: ear 0.49, ear5 0.49, abn_vol_ear 0.49, days_since_ear 0.49, ear_recent 1.00, fin_8k_90 1.00, officer_8k_90 1.00, agreement_8k_90 1.00, n_8k_90 1.00, sue 0.59, ni_sue 0.60, rev_yoy_q 0.40, gross_margin_q 0.24, op_margin_q 0.45, gm_trend_yoy 0.23, opm_trend_yoy 0.42, asset_growth_yoy 0.70, share_chg_yoy 0.64, accruals_q 0.59, cash_runway_q 0.57, log_mcap_pit 0.68, buyback_ttm 0.43, issuance_ttm 0.20, earn_yield 0.61, sales_yield 0.27, sbc_mcap 0.57, rd_mcap 0.26, cfo_yield 0.60, bm_pit 0.64, debt_mcap 0.34, fund_covered 1.00. Survivorship: delistings recovered 2016→ only (pre-2017 survivor-only). Point-in-time: bars ≤ formation date; events by acceptance date (after-open acceptances react the next session); fundamentals by first filing of each fact.

## 4. Exclusions and filters
Same funnel as M-021 (ETFs/index lines removed; ≥126 sessions history; close ≥ $2; 20-day median $vol ≥ $2M; next-session open exists); production floor $10M/day and close ≥ $5; one name per sector in the production selection.

## 5. Target definition and horizon
`y21` = 21-session return from the next session's open, minus the same-date cross-sectional mean (excess over the equal-weight eligible universe; rank-equivalent to any market benchmark). Variants y10, y42 and the close-entry y21_c0 are pre-registered sensitivities. Mean raw 21-session return by year (all eligible): 2017 +1.7%, 2018 -0.7%, 2019 +1.6%, 2020 +2.8%, 2021 +0.6%, 2022 -0.8%, 2023 +0.8%, 2024 +1.3%, 2025 +2.0%, 2026 +2.0%.

## 6. Feature evidence (`results/FEATURE_AUDIT_M022.md`)
Top features by |IC| vs y21 (floored): `sbc_mcap` (+0.026), `buyback_ttm` (+0.025), `sales_yield` (+0.023), `log_price` (-0.023), `fund_covered` (+0.022), `share_chg_yoy` (-0.020), `abn_vol_ear` (+0.017), `px_ath` (+0.016), `rd_mcap` (+0.016), `gm_trend_yoy` (+0.016), `cfo_yield` (+0.015), `rev_yoy_q` (+0.015). Lane F2: the EF block adds information beyond the price block after ATR and size controls (8 features survive both); missingness is informative and kept native; within-date ranks neutralise the coverage-ramp drift; the pooled linear score's IC decays from +0.033 (2016–21) to +0.017 (2022–25); XBRL fits are only meaningful from 2011; core set of 31 in `results/feature_audit_m022.json['recommendation']`.

## 7. Methodology, benchmarks and alternatives (`results/walkforward_m022.json`)
| configuration | learner | label | feats | IC | IC CI | yrs>0 | ra-top10 excess | CI | vs SPY | yrs>SPY | S1 | S2 | S3 | S5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| xgbrank_AEF | xgbrank | y21 | 125 | +0.0014 | [-0.0217, +0.0259] | 5 | +2.79% | [+0.83%, +4.95%] | +2.35% | 8 | 0 | 1 | 1 | 1 |
| xgbrank_core31 | xgbrank | y21 | 31 | -0.0072 | [-0.0323, +0.0181] | 5 | +1.66% | [-0.08%, +3.26%] | +1.28% | 7 | 0 | 0 | 0 | 0 |
| bench_mom121 | bench | y21 | 1 | +0.0071 | [-0.0170, +0.0343] | 0 | +1.30% | [+0.24%, +2.52%] | +1.24% | 7 | 0 | 1 | 1 | 0 |
| **xgb_A** | xgb_reg | y21 | 94 | +0.0244 | [+0.0067, +0.0435] | 9 | +1.05% | [+0.32%, +1.94%] | +0.74% | 6 | 0 | 1 | 0 | 1 |
| xgb_AEF_y42 | xgb_reg | y42 | 125 | +0.0432 | [+0.0246, +0.0635] | 8 | +1.02% | [-0.03%, +1.97%] | +0.47% | 5 | 1 | 0 | 0 | 0 |
| xgb_AEF_y10 | xgb_reg | y10 | 125 | +0.0216 | [+0.0085, +0.0352] | 9 | +0.87% | [+0.48%, +1.35%] | +0.74% | 8 | 0 | 1 | 1 | 0 |
| xgb_AEF_c0 | xgb_reg | y21_c0 | 125 | +0.0257 | [+0.0056, +0.0445] | 8 | +0.80% | [+0.21%, +1.51%] | +0.65% | 6 | 0 | 1 | 0 | 0 |
| xgb_AEF_1000t | xgb_reg | y21 | 125 | +0.0274 | [+0.0079, +0.0468] | 8 | +0.61% | [-0.03%, +1.29%] | +0.34% | 6 | 0 | 0 | 0 | 0 |
| xgb_AEF | xgb_reg | y21 | 125 | +0.0266 | [+0.0069, +0.0451] | 8 | +0.61% | [-0.07%, +1.34%] | +0.36% | 6 | 0 | 0 | 0 | 0 |
| xgb_AEF_from2009 | xgb_reg | y21 | 125 | +0.0311 | [+0.0103, +0.0497] | 8 | +0.61% | [+0.05%, +1.24%] | +0.38% | 5 | 1 | 0 | 0 | 0 |
| ridge_core31 | ridge | y21 | 31 | +0.0089 | [-0.0097, +0.0279] | 6 | +0.60% | [+0.14%, +1.12%] | +0.41% | 7 | 0 | 0 | 0 | 0 |
| bench_ear | bench | y21 | 1 | +0.0005 | [-0.0081, +0.0092] | 0 | +0.58% | [+0.12%, +1.10%] | +0.47% | 5 | 0 | 0 | 0 | 0 |
| xgb_AEF_seed23 | xgb_reg | y21 | 125 | +0.0269 | [+0.0056, +0.0462] | 8 | +0.57% | [-0.04%, +1.30%] | +0.29% | 6 | 0 | 0 | 0 | 0 |
| rule_m011_mom | rule | y21 | 4 | -0.0023 | [-0.0099, +0.0060] | 4 | +0.52% | [-0.83%, +1.89%] | +0.08% | 5 | 0 | 0 | 0 | 0 |
| bench_resid | bench | y21 | 1 | +0.0049 | [-0.0167, +0.0280] | 5 | +0.45% | [-0.62%, +1.42%] | +0.33% | 4 | 0 | 0 | 0 | 0 |
| xgb_AEF_secneutral | xgb_reg | y21 | 125 | +0.0286 | [+0.0115, +0.0464] | 8 | +0.42% | [-0.26%, +1.11%] | +0.12% | 5 | 0 | 0 | 0 | 0 |
| bench_insider | bench | y21 | 1 | -0.0067 | [-0.0162, +0.0036] | 3 | +0.36% | [-0.36%, +1.00%] | +0.13% | 4 | 0 | 0 | 0 | 1 |
| xgb_AEF_from2016 | xgb_reg | y21 | 125 | +0.0221 | [+0.0011, +0.0422] | 6 | +0.32% | [-0.28%, +1.08%] | +0.15% | 5 | 0 | 0 | 0 | 0 |
| xgb_AEF_seed11 | xgb_reg | y21 | 125 | +0.0263 | [+0.0046, +0.0454] | 8 | +0.28% | [-0.40%, +0.99%] | -0.04% | 5 | 0 | 0 | 0 | 0 |
| ridge_AEF | ridge | y21 | 125 | +0.0213 | [+0.0020, +0.0381] | 9 | +0.28% | [-0.19%, +0.78%] | +0.06% | 5 | 0 | 0 | 0 | 0 |
| xgb_AEF_from2011 | xgb_reg | y21 | 125 | +0.0331 | [+0.0137, +0.0529] | 9 | +0.26% | [-0.40%, +0.89%] | -0.03% | 4 | 1 | 0 | 0 | 0 |
| xgb_AEF_deep6 | xgb_reg | y21 | 125 | +0.0307 | [+0.0089, +0.0508] | 8 | +0.26% | [-0.40%, +0.91%] | -0.11% | 6 | 1 | 0 | 0 | 1 |
| xgb_core31 | xgb_reg | y21 | 31 | +0.0165 | [-0.0006, +0.0342] | 7 | +0.08% | [-0.56%, +0.73%] | -0.27% | 5 | 0 | 0 | 0 | 1 |
| xgb_core31_from2011 | xgb_reg | y21 | 31 | +0.0228 | [+0.0058, +0.0404] | 8 | +0.08% | [-0.53%, +0.81%] | -0.13% | 3 | 0 | 0 | 0 | 0 |
| bench_rev1m | bench | y21 | 1 | +0.0142 | [-0.0009, +0.0311] | 7 | +0.04% | [-0.45%, +0.49%] | -0.22% | 4 | 0 | 0 | 0 | 0 |
| xgb_EF | xgb_reg | y21 | 31 | +0.0151 | [-0.0000, +0.0301] | 9 | -0.09% | [-0.67%, +0.44%] | -0.30% | 3 | 0 | 0 | 0 | 1 |
| bench_sue | bench | y21 | 1 | +0.0091 | [-0.0026, +0.0195] | 0 | -0.22% | [-0.72%, +0.28%] | -0.42% | 3 | 0 | 0 | 0 | 0 |
| bench_overnight | bench | y21 | 1 | -0.0233 | [-0.0385, -0.0087] | 3 | -0.23% | [-0.82%, +0.33%] | -0.49% | 3 | 0 | 0 | 0 | 0 |
| bench_atr | bench | y21 | 1 | -0.0114 | [-0.0429, +0.0219] | 4 | -0.32% | [-0.83%, +0.25%] | -0.53% | 4 | 0 | 0 | 0 | 1 |
| bench_random | random | y21 | 1 | +0.0002 | [-0.0020, +0.0021] | 7 | -0.57% | [-1.17%, +0.03%] | -0.75% | 2 | 0 | 0 | 0 | 0 |

30 configurations, 30 ledger entries. Champion selection: CHOSEN AFTER THE FACT (validation V-01/C1): no configuration passed the pre-registered S1 and S2 together, so the SPEC criteria select nothing; xgb_A is a stand-in picked from 30 configurations by a rule written after results (S1 without its 0.03 threshold, restricted to the 21-session label). Under the production selection it does not beat the 12-1 momentum benchmark (paired −0.25pp/entry, CI [−1.77, +1.11]; −6.5pp/yr at book level). Production selection (pre-registered in SPEC §3): PRE-REGISTERED (SPEC §3): top-10 by score / ATR14%, one per sector, >= $10M/day, close >= $5; enter next session (close preferred; gap >= 1xATR vetoed at the open), hold 21 sessions, disaster stop at close < entry - 3xATR14.

## 8. Training protocol
Expanding walk-forward, annual refits 2016–2025, cutoff = 1 Jan − 90 days (21-session label purge + embargo), acceptance window 2025-09→2026-07 scored once by the model fitted through 2025-06; weekly cohorts (every 5th session, weekday rotating); XGBoost hyper-parameters frozen from M-001/M-021 (depth 4, 500 trees, η 0.03; depth-6 and 1000-tree variants logged); seeds 7/11/23; month-block bootstrap CIs.

## 9. Overfitting evidence
CSCV PBO across 30 configurations on the production selection's per-entry net return: 0.10; deflated-Sharpe probability of the CHAMPION's per-entry series: 0.99 (tranche level; the book-level DSR from Lane B2 is 0.75–0.85, and 0.32 if the 5,184 grid cells are counted as trials — S4 FAILS). Seed variance (seeds 7/11/23) and capacity variants (depth 6, 1000 trees) in §7; multiple-testing deflation √(2 ln M) applies to every headline.

## 10. Performance (champion)
| year | IC | ra-top10 excess | ra-top10 vs SPY | top-10 (unconstrained) excess |
|---|---|---|---|---|
| 2016 | +0.0593 | +1.45% | +0.97% | +4.58% |
| 2017 | +0.0231 | -0.11% | -0.24% | +0.88% |
| 2018 | +0.0339 | +2.10% | +1.66% | +0.90% |
| 2019 | +0.0426 | +1.79% | +1.37% | +3.22% |
| 2020 | +0.0133 | +4.26% | +5.27% | +15.54% |
| 2021 | +0.0079 | +0.97% | +0.04% | +2.09% |
| 2022 | -0.0296 | +0.18% | +0.22% | +1.30% |
| 2023 | +0.0241 | -0.57% | -1.49% | -0.28% |
| 2024 | +0.0390 | +0.19% | -0.41% | +2.14% |
| 2025 | +0.0344 | -0.21% | -0.31% | +2.21% |
| accept | +0.0265 | +0.28% | +0.86% | +2.38% |

**Exact book (Lane B2, `results/BACKTEST_M022.md`):** see the report — the champion-class books return +11.7–14.6%/yr with Sharpe 0.5–0.6 and drawdowns of −37% to −54% against SPY's +15.9%/yr, Sharpe 0.89, −34%; no book beats SPY with a CI above zero; the equal-weight universe under the owner's rules returned +9.2%/yr, which the champion beats by +2.5pp (CI spans zero); above SPY in 4 of 5 years 2016–2020 and 0 of 6 since 2021.

## 11. Calibration
Decile realised excess monotone in 0/10 years; d10−d1 median +1.58% (min -1.54%); rank-valid: False. Lift bands by rank bin in `results/lift_bands_xgb_A.json`. No level probability is produced.

## 12–13. Assumptions and limitations
See MODEL_CARD.json `development.assumptions` / `limitations`: next-session entry and 0.25% cost; point-in-time joins; survivorship 2016→; weekly cohorts with purge/embargo; small IC; noisy 10-name basket; recency decay; the equal-weight universe lagged SPY over the test decade so relative skill did not translate into beating SPY.

## 14. Sensitivity, scenarios, stress
Lane B2: 5,184-cell grid (selection × K × hold × stop × entry × floor × cost × sector cap); ATR ≤ 5% cap and the $50M floor reduce drawdown without measurable return gain; worst scenario 2021-02→2022-01 (book −10.9% vs SPY +23.2%); Monte Carlo 12-month P(<0) 31%, P(<−10%) 14%, P(> SPY) 32% for the sector-neutral stand-in.

## 15–17. Implementation, monitoring, governance
Weekly scoring `code/score_m022.py` (list for the next session; close entry preferred; gap veto ≥ 1×ATR at the open; disaster stop 3×ATR); monitoring: freshness, coverage, top-30 overlap, settled 21-session outcomes vs the walk-forward bands; retrain quarterly or on a 2-quarter negative IC; Tier 2; independent validation (Lane V2) before any use beyond a candidate list.


_Rendered 2026-09-09 19:20 by code/docs_m022.py._
