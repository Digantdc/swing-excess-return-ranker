# SWING-EXCESS-RANKER (M-022) PROJECT STATE — resume protocol
Read SPEC.md (v0.2). Resume = first unchecked item. Long jobs = `launchctl submit` (see code/detach.sh note: nohup/setsid died twice).
Data: data/panel.parquet -> symlink to swing-odds-model's panel; EDGAR/XBRL under growth-model/data.

- [x] P0 refined brief + probe + audit (SPEC §0–§3; probe/ copied from swing-odds-model)
- [ ] P1 dataset: code/build_dataset_m022.py (weekly cohorts 2003→, daily from 2025-09; labels y21/y10/y42 excess, close-entry variants, mfe/mae 21; blocks A) → data/dataset_a.parquet; code/build_blocks_m022.py (E/F/X) → data/dataset_m022.parquet; marker state/DATASET_DONE
- [ ] P2 harness code/wf_m022.py (IC / top-10 / risk-adjusted top-10 / tranche book; benchmark ladder; preds saved) → results/walkforward_m022.json
- [ ] P3 lanes: F2 feature audit, B2 book backtest (tranches, disaster stop, costs, scenarios, MC), C2 calibration + PBO
- [ ] P4 champion + finalize (card M-022, scores, monitoring) → platform localhost
- [ ] P5 independent validation (Lane V2) → docs/VAL_M-022_v1.md
- [ ] P6 owner report; vendor-comparison protocol document (docs/BENCHMARK_PROTOCOL.md)
## Job log
