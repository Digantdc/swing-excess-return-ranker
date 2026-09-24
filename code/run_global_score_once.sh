#!/bin/zsh
cd "$(dirname "$0")/.."; export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3
echo "$(date '+%F %T') score_global --refit"; "$PY" code/score_global.py --refit || echo "SCORE FAILED"
"$PY" code/monitor_global.py || echo "MONITOR FAILED"
echo "$(date '+%F %T') done" > state/GLOBAL_SCORE2_DONE; launchctl remove com.digant.m022.globalscore 2>/dev/null
