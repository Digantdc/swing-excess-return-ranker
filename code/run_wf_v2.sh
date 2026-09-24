#!/bin/zsh
# M-022 v2 Lane U — one-shot detached walk-forward of the SPEC §4.1 US retrains, then the full v2 evaluation.
# Launch with:  code/run_wf_v2.sh submit      (submits itself as a one-shot launchd job)
# Payload run:  launchctl submit -l com.digant.m022.wfv2 -o state/wf_v2.log -e state/wf_v2.log -- /bin/zsh code/run_wf_v2.sh
cd "$(dirname "$0")/.."
ROOT="$PWD"
if [ "$1" = "submit" ]; then
  launchctl remove com.digant.m022.wfv2 2>/dev/null
  rm -f "$ROOT/state/WF_V2_DONE"
  launchctl submit -l com.digant.m022.wfv2 -o "$ROOT/state/wf_v2.log" -e "$ROOT/state/wf_v2.log" -- /bin/zsh "$ROOT/code/run_wf_v2.sh"
  echo "submitted com.digant.m022.wfv2 -> $ROOT/state/wf_v2.log"
  exit 0
fi
export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" OMP_NUM_THREADS=6
export PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3
echo "=== M-022 v2 Lane U start $(date '+%F %T') ==="
# one process per config: peak memory is released between configs (cap 5 GB, xgboost n_jobs=6)
for c in xgb_A_hl4 xgb_AEF_hl4 xgb_A_hl8 xgb_A_seed11 xgb_A_seed23; do
  echo "--- $c $(date '+%T') ---"
  $PY "$ROOT/code/wf_m022_v2.py" train "$c" || echo "FAILED $c"
done
echo "--- eval $(date '+%T') ---"
$PY "$ROOT/code/wf_m022_v2.py" eval
echo "=== done $(date '+%F %T') ==="
date '+%Y-%m-%d %H:%M' > "$ROOT/state/WF_V2_DONE"
launchctl remove com.digant.m022.wfv2
