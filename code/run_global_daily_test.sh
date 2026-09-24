#!/bin/zsh
cd "$(dirname "$0")/.."; export PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin HOME="${HOME:-/Users/$(id -un)}"
FORCE_RUN=1 /bin/zsh code/run_global_daily.sh; echo "$(date '+%F %T') test done rc=$?" > state/GLOBAL_DAILY_TEST_DONE; launchctl remove com.digant.m022.globaldailytest 2>/dev/null
