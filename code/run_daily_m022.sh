#!/bin/zsh
# M-022 daily shadow scoring: refreshes the shared panel (M-021 step, its own job retired 2026-10-26). Rebuilds the weekly dataset
# (~6 min), scores the last session, monitors, refreshes the platform feed. monitor runs on every exit path.
set -uo pipefail
PY="${PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"; DIR="$(cd "$(dirname "$0")/.." && pwd)"; cd "$DIR"
DASH="${COCKPIT_DIR:-$DIR/../sp500-dashboard}"; export COCKPIT_DIR="$DASH"   # the cockpit checkout that holds the TradingView-built panels
export PYTHONWARNINGS=ignore; ts() { date '+%F %H:%M:%S'; }; RC=0
finish() { "$PY" code/monitor_m022.py || echo "$(ts) monitor FAILED"; "$PY" "$DASH/pipeline/engine_models.py" >/dev/null 2>&1 || echo "$(ts) WARN engine"; echo "$(ts) end rc=$RC"; }
trap finish EXIT
echo "$(ts) start"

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
# data/panel.parquet links to the M-021 panel. M-021's daily job used to extend it each night; that job was retired
# 2026-10-26 (D-007) and the panel froze at 2026-10-23, so M-022 now runs the same idempotent refresh step itself.
# Since 2026-12-17 it runs its OWN copy, code/refresh_panel.py: a store-confirmed >40% move appends, a split re-seed
# rescales the panel history, a symbol awaiting a store repair is held and logged (results/monitoring/panel_refresh.json).
# The swing-odds-model copy skipped every >40% mover without moving its reference, freezing 51 names (09-25..12-15).
"$PY" "$DIR/code/refresh_panel.py" || echo "$(ts) WARN refresh_panel failed — scoring the panel as it stands"
HAVE=$("$PY" -c "import pandas as pd; d=pd.read_parquet('data/panel.parquet', columns=['date']); print(str(d.date.max().date()))")
DONE=$("$PY" -c "import json,os; print(json.load(open('results/scores_meta.json')).get('as_of','') if os.path.exists('results/scores_meta.json') else '')")
if [ "$DONE" = "$HAVE" ] && [ "${FORCE_RUN:-0}" != "1" ]; then echo "$(ts) already scored $HAVE"; exit 0; fi
"$PY" code/build_dataset_m022.py > state/daily_build.log 2>&1 || { echo "$(ts) build A FAILED"; RC=1; exit 1; }
"$PY" code/build_blocks_m022.py >> state/daily_build.log 2>&1 || { echo "$(ts) build blocks FAILED"; RC=1; exit 1; }
"$PY" code/score_m022.py || { echo "$(ts) score FAILED"; RC=1; exit 1; }
echo "$(ts) scored $("$PY" -c 'import json;m=json.load(open("results/scores_meta.json"));print(m["as_of"], m["picks"])')"
