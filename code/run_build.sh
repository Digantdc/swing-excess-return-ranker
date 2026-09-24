#!/bin/zsh
cd "$(dirname "$0")/.."
export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
python3 code/build_dataset_m022.py && python3 code/build_blocks_m022.py
launchctl remove com.digant.m022.build 2>/dev/null   # one-shot: launchd would otherwise re-run a submitted job
