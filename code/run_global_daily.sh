#!/bin/zsh
# M-022 v2 global blocs — daily shadow scoring (10:05 SGT, after the US job). Rebuilds the 21 market datasets from the dashboard panel,
# re-assembles data/dataset_global.parquet, refits the boosters on Mondays (weekly cadence = the validated operating convention), scores the
# last complete session per market, monitors, refreshes the platform feed. Idempotent on the global as_of. monitor runs on every exit path.
set -uo pipefail
PY="${PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"; DIR="$(cd "$(dirname "$0")/.." && pwd)"; cd "$DIR"
DASH="${COCKPIT_DIR:-$DIR/../sp500-dashboard}"; export COCKPIT_DIR="$DASH"   # the cockpit checkout that holds the TradingView-built panels
export PYTHONWARNINGS=ignore; ts() { date '+%F %H:%M:%S'; }; RC=0
finish() { "$PY" code/monitor_global.py || echo "$(ts) monitor global FAILED"; "$PY" "$DASH/pipeline/engine_models.py" >/dev/null 2>&1 || echo "$(ts) WARN engine"; echo "$(ts) end rc=$RC"; }
trap finish EXIT
echo "$(ts) start global"
[ -f results/global/champion.json ] || { echo "$(ts) no champion.json — global scoring not enabled"; exit 0; }
HAVE=$("$PY" -c "import pandas as pd; d=pd.read_parquet('$DASH/data/ohlcv.parquet', columns=['date']); print(str(d.date.max().date()))")
DONE=$("$PY" -c "import json,os; m=json.load(open('results/global/scores_meta.json')) if os.path.exists('results/global/scores_meta.json') else {}; print(m.get('panel_date',''))")
if [ "$DONE" = "$HAVE" ] && [ "${FORCE_RUN:-0}" != "1" ]; then echo "$(ts) already scored panel $HAVE"; exit 0; fi
for M in "China" "Japan" "India" "Hong Kong" "Taiwan" "Korea" "Canada" "Australia" "UK" "Singapore" "Germany" "France" "Switzerland" "Netherlands" "Italy" "Spain" "Sweden" "Denmark" "Norway" "Poland" "Finland"; do
  MARKET="$M" "$PY" code/build_dataset_mkt.py > state/global_daily_build.log 2>&1 || { echo "$(ts) build $M FAILED"; RC=1; }
done
"$PY" code/build_global.py >> state/global_daily_build.log 2>&1 || { echo "$(ts) build_global FAILED"; RC=1; exit 1; }
REFIT=""; [ "$(date +%u)" = "1" ] && REFIT="--refit"; [ "${FORCE_REFIT:-0}" = "1" ] && REFIT="--refit"
"$PY" code/score_global.py $REFIT || { echo "$(ts) score global FAILED"; RC=1; exit 1; }
"$PY" -c "import json; m=json.load(open('results/global/scores_meta.json')); m['panel_date']='$HAVE'; json.dump(m, open('results/global/scores_meta.json','w'), indent=1)"
echo "$(ts) scored: $("$PY" -c 'import json;b=json.load(open("results/global/picks_latest.json"));print({k:(v["status"],v["picks"][:5]) for k,v in b.items()})')"
