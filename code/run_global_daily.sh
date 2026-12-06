#!/bin/zsh
# M-022 v2 global blocs — daily shadow scoring (10:05 SGT, after the US job). Builds the last 30 sessions of the 21 market datasets from the
# dashboard panel, scores the last complete session per market with the weekly boosters (refit by run_global_refit.sh, Sun 02:30 SGT — weekly
# cadence = the validated operating convention), monitors, refreshes the platform feed. Idempotent on the global as_of. monitor runs on every
# exit path.
set -uo pipefail
PY="${PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"; DIR="$(cd "$(dirname "$0")/.." && pwd)"; cd "$DIR"
DASH="${COCKPIT_DIR:-$DIR/../sp500-dashboard}"; export COCKPIT_DIR="$DASH"   # the cockpit checkout that holds the TradingView-built panels
export PYTHONWARNINGS=ignore; ts() { date '+%F %H:%M:%S'; }; RC=0
finish() { "$PY" code/monitor_global.py || echo "$(ts) monitor global FAILED"; "$PY" "$DASH/pipeline/engine_models.py" >/dev/null 2>&1 || echo "$(ts) WARN engine"; echo "$(ts) end rc=$RC"; }
trap finish EXIT
echo "$(ts) start global"
[ -f results/global/champion.json ] || { echo "$(ts) no champion.json — global scoring not enabled"; exit 0; }

# Hard gate: do not touch the shared panel until the close job has finished this
# session (close_session_<date>.done). serial_job's 120-min run-anyway used to let
# this script start mid-write. SKIP_CLOSE_GATE=1 bypasses (emergency only).
if [ "${SKIP_CLOSE_GATE:-0}" != "1" ]; then
  "$PY" "$DIR/code/wait_for_close.py" --cockpit-dir "$DASH" || {
    _gate_rc=$?
    if [ "$_gate_rc" -eq 2 ]; then
      echo "$(ts) SKIP: close job has not finished this session before the deadline — not scoring a partial panel"
      exit 0
    fi
    echo "$(ts) close gate failed rc=$_gate_rc"
    RC=1; exit 1
  }
fi
HAVE=$("$PY" -c "import pandas as pd; d=pd.read_parquet('$DASH/data/ohlcv.parquet', columns=['date']); print(str(d.date.max().date()))")
DONE=$("$PY" -c "import json,os; m=json.load(open('results/global/scores_meta.json')) if os.path.exists('results/global/scores_meta.json') else {}; print(m.get('panel_date',''))")
if [ "$DONE" = "$HAVE" ] && [ "${FORCE_RUN:-0}" != "1" ]; then echo "$(ts) already scored panel $HAVE"; exit 0; fi
# The weekly refit runs on its own at night (run_global_refit.sh). This job refits only with FORCE_REFIT=1, or as a safety net when no model
# file is newer than 9 days (the weekly job missed a week): that path is the full ~13 GB rebuild, in the daytime.
REFIT=""; [ "${FORCE_REFIT:-0}" = "1" ] && REFIT="--refit"
if [ -z "$(find models -name 'global_*_s7.ubj' -mtime -9 2>/dev/null)" ]; then echo "$(ts) WARN no model refit in 9 days (weekly job missed): refitting here"; REFIT="--refit"; fi
# Daily runs build only the last 30 sessions per market (TAIL; ~4 GB peak) and score from data/dataset_global_tail.parquet. The full ten-year
# rebuild (~13 GB peak for China) runs for a refit, when the full dataset is missing or over 8 days old, or with FULL_BUILD=1.
MODE=(); DSMODE=()
if [ -z "$REFIT" ] && [ "${FULL_BUILD:-0}" != "1" ] && [ -f data/dataset_global.parquet ] && [ -z "$(find data/dataset_global.parquet -mtime +8)" ]; then
  MODE=(TAIL=30); DSMODE=(DS=data/dataset_global_tail.parquet)
fi
echo "$(ts) build mode: ${MODE[*]:-full}"
for M in "China" "Japan" "India" "Hong Kong" "Taiwan" "Korea" "Canada" "Australia" "UK" "Singapore" "Germany" "France" "Switzerland" "Netherlands" "Italy" "Spain" "Sweden" "Denmark" "Norway" "Poland" "Finland"; do
  env "${MODE[@]}" MARKET="$M" "$PY" code/build_dataset_mkt.py > state/global_daily_build.log 2>&1 || { echo "$(ts) build $M FAILED"; RC=1; }
done
env "${MODE[@]}" "$PY" code/build_global.py >> state/global_daily_build.log 2>&1 || { echo "$(ts) build_global FAILED"; RC=1; exit 1; }
env "${DSMODE[@]}" "$PY" code/score_global.py $REFIT || { echo "$(ts) score global FAILED"; RC=1; exit 1; }
"$PY" -c "import json; m=json.load(open('results/global/scores_meta.json')); m['panel_date']='$HAVE'; json.dump(m, open('results/global/scores_meta.json','w'), indent=1)"
echo "$(ts) scored: $("$PY" -c 'import json;b=json.load(open("results/global/picks_latest.json"));print({k:(v["status"],v["picks"][:5]) for k,v in b.items()})')"
