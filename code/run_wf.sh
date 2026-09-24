#!/bin/zsh
cd "$(dirname "$0")/.."
export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
while [ ! -f state/DATASET_DONE ]; do sleep 60; done
DONE_MARK=WF_DONE python3 code/wf_m022.py bench_random bench_atr bench_rev1m bench_mom121 bench_resid bench_ear bench_sue bench_insider bench_overnight rule_m011_mom \
  xgb_A xgb_AEF xgb_EF ridge_AEF xgbrank_AEF xgb_AEF_secneutral xgb_AEF_y10 xgb_AEF_y42 xgb_AEF_c0 xgb_AEF_from2009 xgb_AEF_from2016 xgb_AEF_seed11 xgb_AEF_seed23 xgb_AEF_deep6 xgb_AEF_1000t
launchctl remove com.digant.m022.wf 2>/dev/null
