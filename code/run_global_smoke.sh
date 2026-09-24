#!/bin/zsh
cd "$(dirname "$0")/.."; export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3
echo "$(date '+%F %T') build_global"; "$PY" code/build_global.py || echo "BUILD FAILED"
echo "$(date '+%F %T') smoke wf"; QUICK=1 WF_OUT=results/global/wf_smoke.json DONE_MARK=GLOBAL_SMOKE_DONE "$PY" code/wf_global.py G_bench_mom121 G_pooled G_pm_Japan G_transfer_US
echo "$(date '+%F %T') smoke done"; launchctl remove com.digant.m022.globalsmoke 2>/dev/null
