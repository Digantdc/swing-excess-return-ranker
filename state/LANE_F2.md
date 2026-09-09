# LANE F2 — feature audit (M-022)
Data: dataset_m022.parquet, matured_21==1 & daily==0 -> 1,808,205 rows x 124 feats, 1141 weekly cohorts
2003-01-02..2025-08-28; floor log_dv20>=ln(1e7) keeps 70.2%; daily rows (2025-09->) never read.
Pipeline: f2_prep.py -> f2_lib.py (IC/month-block CI/PSI) -> f2_audit.py (stages 1-9) -> f2_report.py;
runner f2_run.sh pins 2 threads; log state/f2_audit.log. Out: results/feature_audit_m022.json (27
sections) + results/FEATURE_AUDIT_M022.md (488 lines).  FINDINGS:
- Top IC (floored y21) is EF-led: sbc_mcap +.0258, buyback_ttm +.0245, sales_yield +.0235, log_price
  -.0235, fund_covered +.0224, share_chg_yoy -.0198, abn_vol_ear +.0172, px_ath +.0164 — all with a
  RISING horizon profile (y42>y21>y10), so the 21-session choice is on the right side.
- 14 features are date-level (constant within a cohort) -> no cross-sectional IC by construction.
- 8 sign conflicts: sbc_mcap (+ not -), ins_net_90 (insider buying predicts UNDERperformance t -3.7),
  overnight_21/63 (neg), earn_window (+), rvol5, sec_r_21d, agreement_8k_90.
- Coverage: E block (8-K 2.02 EAR) flat ~.50 since 2003; F block (XBRL) 0.00 pre-2009, usable from 2010;
  5 feats <30%. Missingness is INFORMATIVE and one-directional — uncovered names rank 1.2-1.7 pct-points
  lower in y21 (t to -8.7) -> never median-fill; keep NaN + the coverage flags.
- EF adds beyond A: 14/32 keep |t|>=2 vs the residual of an A-only score (retained .65-1.05); 8 survive
  BOTH ATR and size tercile controls -> not a vol or size proxy. 11/20 of the global top-20 survive both.
- Drift: headline PSI flags 27 EF feats, 17 are coverage-ramp only (covered-only PSI <=.10); the 10
  "true" ones are never-missing flags whose incidence ramped with EDGAR. Within-date ranking neutralises
  this (a within-date constant cannot rank) -> start EF fits at 2011.
- RECENCY WARNING: the 8-feat pooled score decays 05-09 +.046 / 10-15 +.064 (in-sample) -> 16-21 +.033
  -> 22-25 +.0173 OOS; 9/31 core feats flip sign in 2022-25. Full-sample ICs overstate the present.
- Core 31 (20 A / 11 EF); 93 dropped (39 redundant |rho|>=.8, 14 date-level, 5 sub-30% cov, rest no
  signal). Criticality: 1 SEC XBRL (8 core feats, thinnest source, biggest IC), 2 price panel (13), 3
  earnings calendar, 4-5 8-K, then Form 4 / sector / EW / VIX.
LANE_F2 DONE
