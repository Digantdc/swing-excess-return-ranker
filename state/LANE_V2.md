# LANE V2 — independent validation of M-022 (2026-09-09)

Deliverables: docs/VAL_M-022_v1.md · validation/synthesis.json · validation/observations.json
Code: code/v2_lib.py + v2_01_replicate, v2_03_data, v2_03b_ef, v2_03c_surv, v2_04_perf, v2_05_robust,
v2_06_score, v2_07_calib, v2_08_book → validation/v2_*.json

RATINGS
- Use A, ranked candidate list for discretionary swing selection: FIT WITH CONDITIONS (C1-C5 before reliance)
- Use B, autopilot 10-name book to beat SPY: NOT FIT
Findings: 6 High, 8 Medium, 5 Low (19). Conditions C1-C7, owner Digant, due 2026-09-16 / 09-30 / 12-09.

REPLICATION: complete. IC +0.0244, ra-top10 +1.050%, top10 +3.312%, atr5 +0.763%, top5 +1.806%,
accept +0.282%/+0.861%, all ten fold ICs, book CAGR 11.97% / beta 0.943 / alpha t -0.08 — all reproduce
from independent code to <=1e-4. Own re-fit of the champion reproduces scores_today.csv at rho 1.0000
(2,918 names) with all ten picks identical. Labels, r_21d, ATR14, SUE exact by hand; EAR to 2.6e-4.

HIGH FINDINGS
V-01 champion rule called pre-registered is not in SPEC, written 16:51 after 7 configs' results existed
V-02 0 of 30 configs pass S1+S2; champion fails S1/S3/S4; card still says "validated signal"
V-03 S4 absent from the gates; DSR 1.00 quoted is another config's on 4x-overlapping tranches (true 0.75-0.85)
V-04 champion - 12-1 momentum = -0.25pp/entry CI [-1.77,+1.11]; -6.5pp/yr book — fails its own vendor protocol
V-05 2021-2026 book +0.28%/yr vs SPY +14.9% AND vs its own EW universe +9.7% ("bad pond" defence reverses)
V-06 ~95% survivor-only decade; EDGAR map matches 0% of 153 dead names, so coverage flags encode survival

THE ONE THING MOST WRONG: the model was chosen on capability (per-entry excess) after the money test had
already been run and failed — the rule that picked xgb_A is S1 with its threshold removed, written after
the results were visible, and the champion loses to a one-line 12-1 momentum rule under the project's own
production selection.

LANE_V2 DONE
