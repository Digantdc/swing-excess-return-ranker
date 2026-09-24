#!/bin/zsh
cd "$(dirname "$0")/.."
export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
while [ ! -f state/WF2_DONE ]; do sleep 60; done
python3 code/c2_calib_pbo.py
launchctl remove com.digant.m022.calib 2>/dev/null
