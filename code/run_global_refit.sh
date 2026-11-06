#!/bin/zsh
# M-022 v2 global blocs — weekly refit (Sun 02:30 SGT, while the Mac is idle). Rebuilds the full ten-year datasets for the 21 markets and
# data/dataset_global.parquet (peaks ~13 GB, which is why it runs at night), then refits the boosters on every matured row
# (score_global.py --refit --fit-only). It scores nothing: the next daily run (run_global_daily.sh, which builds only the last 30 sessions)
# loads the new models. Skips when the models were already refit on the current panel (FORCE_RUN=1 overrides).
set -uo pipefail
PY="${PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"; DIR="$(cd "$(dirname "$0")/.." && pwd)"; cd "$DIR"
DASH="${COCKPIT_DIR:-$DIR/../sp500-dashboard}"; export COCKPIT_DIR="$DASH"   # the cockpit checkout that holds the TradingView-built panels
export PYTHONWARNINGS=ignore; ts() { date '+%F %H:%M:%S'; }; RC=0
trap 'echo "$(ts) end refit rc=$RC"' EXIT
echo "$(ts) start global refit"
[ -f results/global/champion.json ] || { echo "$(ts) no champion.json — global scoring not enabled"; exit 0; }
HAVE=$("$PY" -c "import pandas as pd; d=pd.read_parquet('$DASH/data/ohlcv.parquet', columns=['date']); print(str(d.date.max().date()))")
DONE=$("$PY" -c "import json,os; p='state/global_refit_done.json'; print(json.load(open(p)).get('panel_date','') if os.path.exists(p) else '')")
if [ "$DONE" = "$HAVE" ] && [ "${FORCE_RUN:-0}" != "1" ]; then echo "$(ts) already refit on panel $HAVE"; exit 0; fi
: > state/global_refit_build.log
# same market list as run_global_daily.sh
for M in "China" "Japan" "India" "Hong Kong" "Taiwan" "Korea" "Canada" "Australia" "UK" "Singapore" "Germany" "France" "Switzerland" "Netherlands" "Italy" "Spain" "Sweden" "Denmark" "Norway" "Poland" "Finland"; do
  MARKET="$M" "$PY" code/build_dataset_mkt.py >> state/global_refit_build.log 2>&1 || { echo "$(ts) build $M FAILED"; RC=1; }
done
"$PY" code/build_global.py >> state/global_refit_build.log 2>&1 || { echo "$(ts) build_global FAILED"; RC=1; exit 1; }
"$PY" code/score_global.py --refit --fit-only || { echo "$(ts) refit FAILED"; RC=1; exit 1; }
"$PY" -c "import json,time; json.dump({'panel_date': '$HAVE', 'ts': time.strftime('%Y-%m-%d %H:%M')}, open('state/global_refit_done.json','w'), indent=1)"
echo "$(ts) refit on panel $HAVE: $("$PY" -c 'import json,glob; print([(m.split("/")[-1], json.load(open(m))["train_through"]) for m in sorted(glob.glob("models/global_*_meta.json"))])')"
