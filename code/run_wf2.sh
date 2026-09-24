#!/bin/zsh
cd "$(dirname "$0")/.."
export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
while [ ! -f state/WF_DONE ]; do sleep 60; done
DONE_MARK=WF2_DONE python3 code/wf_m022.py xgb_core31 xgb_core31_from2011 ridge_core31 xgb_AEF_from2011 xgbrank_core31
launchctl remove com.digant.m022.wf2 2>/dev/null
