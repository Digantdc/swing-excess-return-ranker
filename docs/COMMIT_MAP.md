# Commit map — history rewrite of 2026-09-24

Before the first push the history was rewritten with `git filter-branch --index-filter` to remove
`state/b2_cache/panel_mat.npz` (77 MB panel cache) from every commit and to replace local absolute paths in text files.
Commit order, authors, dates, messages and every tree except those two changes are unchanged; the final tree is
byte-identical. Documents and dataset metadata written before the rewrite cite the old hashes; use this table.

| old | new | subject |
|---|---|---|
| e0fc2a7 | 722588f | M-022 scaffold: spec v0.2, builders (A+X, E+F blocks), harness |
| 04f2609 | 6c80104 | M-022 v1: 30-config walk-forward, lanes F2/B2/C2, champion xgb_A by pre-registered rule, card + scorer + daily |
| 13522d6 | 306cb40 | M-022: independent validation (FIT WITH CONDITIONS as a candidate list / NOT FIT as a book) merged; C1–C5, C |
| e3d7616 | 36f94c6 | M-022 card: open-finding counts on the strip |
| e409c09 | 7f02095 | M-022 monitor: rank-correlation instability trigger (baseline measured by code/stability_probe.py), momentum b |
| e80cc70 | 544f67e | M-022 state: note the platform gap for live monitor verdicts |
| e1bdae3 | 26c79c5 | M-022 v2: pre-registered programme (SPEC §4) — US challengers, global coverage, champion-swap rules |
| e13a1eb | 4715028 | M-022 v2: per-market builder (21 TradingView markets), index puller, global assembler + walk-forward harness,  |
| 396b6f6 | 0d37051 | M-022 v2: global harness smoke-tested end to end (6.9M rows, 22 markets); scorer + bloc monitor; survivorship  |
| 57d0359 | 02ff71d | M-022 v2: state checkpoint; harness log fix |
| 88a11e6 | d0ac983 | M-022 v2: V-S1(b) survivorship test on the champion's own predictions pre-registered; US_dash guard |
| 9f47fd5 | 524d92d | M-022 v2: global daily job (plist not loaded), report generator (tested on the smoke output) |
| a1cd71e | 0de9932 | M-022 v2 Lane U: US challengers (SPEC 4.1) - no champion swap, no rule swap, S3h fails |
| afed342 | 55f8829 | M-022 v2 Lane U: report - turnover window caveat for ens_5 |
| 64739df | 93368bb | M-022 v2: Lane U closed (no swap), Lane V3 brief |
| b33f888 | 662e180 | M-022 v2 Lane V3: US replication exact; rank-scale mechanism confirmed; V-S1(b) underpowered (High); 4 markets |
| 6853851 | 1b9b5cb | M-022 v2 Lane V3: pre-walk-forward global anchors — benchmark ladder per market, survivor universe vs index |
| 9a381df | 07f4eb8 | M-022 v2 Lane V3: progress checkpoint before the global walk-forward |
| 2cede96 | 69cfb7f | M-022 v2 Lane V3: V-S1(a) would not close F-V3-01 either (0.75% of rows vs V-S1(b)'s 1.13%) |
| a3443aa | 35b546d | M-022 v2 Lane V3: replace an unmeasured RSS figure with the measured column loads |
| be33c44 | 59e9b95 | M-022 v2: global walk-forward results (18 configs), champion G_pooled by the pre-registered rule, global repor |
| d44a83a | 586e9c3 | M-022 v2: change memo (validation verdict and first scoring to be filled by Lane D) |
| 0894bf3 | 973036b | M-022 v2 scorer: include the thinned daily-era cohorts in the production refit window |
| 4cda415 | a896e64 | M-022 v2: Lane D brief |
| 4ba46ee | 4ffbebd | M-022 v2 Lane V3b: Part 2 (global) validation complete — replication exact, S2g decomposed, Europe bloc High |
| 2006d91 | 66bbaa3 | M-022 v2: validation conditions U2-1/3/5/6/7 + F-V3-16 applied — gates per SPEC wording, NOT MEASURABLE expl |
| e54ad40 | 2b2f58a | M-022 v2 Lane D: DEV v2 document, model card v2 (strict-valid), change-memo placeholders, platform registratio |
| 83edd05 | 55ef1da | M-022 v2 Lane D: note the measured feature counts (F-V3-11) in the DEV v2 document |
| e366c56 | 5abd72d | M-022 v2: first validated production run (lists India + Korea, SHADOW, challenger beside), global daily job in |
| ea7bf86 | 945c89f | M-022 v2: closeout — daily job installed, public deploy left to the owner/21:00 job, open conditions listed |
| adfabb5 | e0b8643 | M-022: shadow outputs from the 11:40 US and 12:05 global runs |
| 82562dc | 669d118 | M-022: shadow outputs from the 2026-09-24 US (09:40/11:40) and global (10:05/12:05) runs |
| aa4aaf1 | 2421c86 | M-022 global monitor: count freshness in panel sessions, flag partial as_of bars |
| e9359ee | f1542e4 | Prepare for GitHub: drop the 77MB panel cache from history, scrub local paths, README, requirements, data mani |
