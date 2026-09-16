# LANE U — M-022 v2 US challengers (SPEC §4.1). Owner of this lane: the Lane U agent. Main session owns everything else.
Scope: implement and run the pre-registered US challengers on the IDENTICAL v1 folds, evaluate every selection rule, the hedged
expression and the daily-era turnover, apply the champion-swap rule EXACTLY as written in SPEC §4.1, and write the report.
Read first: SPEC.md §0–§3 (v1) and §4.1; code/wf_m022.py (library — DO NOT EDIT); results/walkforward_m022.json (v1 numbers);
validation/wf_preds/<config>.parquet (saved v1 OOS preds: fdate, symbol, pred; identical folds); data/dataset_m022.parquet (2.56M rows,
162 cols — load ONLY the columns you need: fdate, symbol, sector, daily, y21, r_o1_c21, spy_ret_21, atr_pct14, beta_63, log_dv20, mae_21,
r_12_1, matured_21 + the feature list from results/dataset_a_meta.json / dataset_meta.json for retrains).
Deliverables (all inside this repo):
1. code/wf_m022_v2.py — imports wf_m022 as W (reuse W.load/W.rank_transform/W.feats_A/W.feats_EF/W.boot/W.screening; write your own
   fit with sample_weight for the decay configs; do not monkey-patch W). Configs: xgb_A_hl4, xgb_AEF_hl4, xgb_A_hl8 (weights 0.5^(age_years/HL),
   age = fold cutoff − fdate), xgb_A_seed11, xgb_A_seed23 (retrains), xgb_A_3seed (mean of seeds 7/11/23 preds; seed 7 = saved v1 xgb_A),
   ens_A_AEF, ens_5 (mean within-date pct-rank of saved preds; member lists fixed in SPEC), xgb_A_mom (0.5·rank(pred)+0.5·rank(r_12_1)).
   Rules for EVERY config incl. the incumbent xgb_A: top10_ra_sector, top10_ra_margin, top10_rankblend, top10_ra_floor100, top5_ra_sector
   (definitions in SPEC §4.1; floored rows log_dv20 >= ln(1e7) except floor100 = ln(1e8)). Hedged book per config×rule (SPEC §4.1 formula).
   Paired month-block bootstrap CIs vs the incumbent for per-date IC and per-date production-rule excess (same dates only).
   Turnover per config×rule on the daily era (daily==1, fdate >= 2025-09-01, accept-fold preds): mean overlap of consecutive daily lists.
   Output results/walkforward_m022_v2.json (+ validation/wf_preds/<v2 config>.parquet for retrained/ensemble preds) and the swap decision.
2. code/run_wf_v2.sh — one-shot launchd job (launchctl submit -l com.digant.m022.wfv2 -o state/wf_v2.log -e state/wf_v2.log -- /bin/zsh ...);
   the script MUST end with `launchctl remove com.digant.m022.wfv2`; marker state/WF_V2_DONE. xgboost n_jobs=6. Peak memory <= 5 GB.
3. results/US_V2_REPORT.md — tables: config × rule (IC, CI, yrs>0, excess/entry + CI, vs SPY, beta-adj, hedged book ann/Sharpe/DD vs SPY,
   turnover); paired differences vs xgb_A with CIs; the champion-swap and rule-swap decisions by the SPEC rule (quote it); S3h verdict;
   one paragraph "what this means" in plain English. Numbers only from results/walkforward_m022_v2.json.
4. Append to experiments.log BEFORE each retrain; keep this file's "Progress" section <= 12 lines, updated at each milestone.
Rules: never touch data/panel.parquet, data/dataset_m022.parquet, results/walkforward_m022.json, MODEL_CARD.json; no post-hoc configs
(anything extra is labelled "post-hoc" in the ledger and excluded from the swap decision); report honestly, negative results included.
## Progress  (LANE U COMPLETE 2026-09-17 06:35 SGT)
- Repro gate PASSED before any retrain: re-evaluating the saved v1 xgb_A preds reproduces v1 pooled EXACTLY (IC +0.0244475,
  ra-top10 +1.04997%, vs SPY +0.73849%, top5 +1.80638%, 486 dates; max abs diff 0.0).
- experiments.log appended 05:25 BEFORE the retrains. No post-hoc configurations were run - everything is SPEC §4.1.
- 5 retrains ran detached (launchd com.digant.m022.wfv2, 05:42->06:29, job removed itself, marker WF_V2_DONE, peak 3.96 GB):
  hl4/AEF_hl4/hl8/seed11/seed23; derived 3seed, ens_A_AEF, ens_5, xgb_A_mom. All 9 + incumbent on 5 rules + hedge + turnover.
- CHAMPION SWAP: NO. 0 of 7 challengers clear both legs. Best ranking = ens_5 (IC +0.0321 vs +0.0244) but paired dIC
  +0.0076 [-0.0009,+0.0169] includes 0 and its production excess is -0.99pp [-1.95,-0.08]. Decay lifts IC (hl4 +0.0282,
  AEF_hl4 +0.0306) and costs -0.70pp / -0.57pp of top-10 excess. xgb_A_3seed is a null (dIC +0.0004, dExcess +0.04pp).
- RULE SWAP: NO. 3 of 4 alternatives clear the excess leg, none is >=10 turnover points cheaper (top5 earns +0.76pp
  [+0.36,+1.22] but churns MORE). S3h: FAIL - hedged-SPY +0.50% CI [-0.43,+1.58] (6/10 yrs), Sharpe 0.68 vs 0.92, DD -34.7% vs -20.0%.
- Delivered: code/wf_m022_v2.py, code/run_wf_v2.sh, results/walkforward_m022_v2.json, results/US_V2_REPORT.md, 9 pred files.
