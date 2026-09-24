#!/bin/zsh
# M-022 v2 global walk-forward: waits for the market builds, a clock gate (>= 11:00 SGT, after the dashboard/M-021/M-022 morning jobs) and
# >= 6 GB of free+inactive memory; then assembles data/dataset_global.parquet and runs every pre-registered config. Marker state/GLOBAL_WF_DONE.
cd "$(dirname "$0")/.."; export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3; ts() { date '+%F %T'; }
while [ ! -f state/MKT_DATASET_DONE ]; do sleep 120; done; echo "$(ts) builds done"
now() { echo $((10#$(date +%H)*100+10#$(date +%M))); }; while [ "$(now)" -lt "${GATE:-0800}" ]; do sleep 300; done; echo "$(ts) clock gate passed"
freegb() { vm_stat | awk '/Pages (free|inactive|speculative)/ {gsub("\\.","",$NF); s+=$NF} END {printf "%d", s*16384/1073741824}'; }
while [ "$(freegb)" -lt 6 ]; do echo "$(ts) waiting for memory ($(freegb) GB free)"; sleep 300; done
if [ ! -f data/dataset_global.parquet ] || [ "${REBUILD:-0}" = "1" ]; then "$PY" code/build_global.py || { echo "$(ts) build_global FAILED"; launchctl remove com.digant.m022.globalwf; exit 1; }; fi
"$PY" code/wf_global.py G_bench_random G_bench_atr G_bench_rev1m G_bench_mom121 G_bench_resid G_ridge_pooled G_transfer_US G_pooled G_pooled_exUS G_pooled_hl4 G_pooled_mkcat G_pm_China G_pm_Japan G_pm_India G_pm_Hong_Kong G_pm_Taiwan G_pm_Korea G_pm_Canada
echo "$(ts) done"; launchctl remove com.digant.m022.globalwf 2>/dev/null
