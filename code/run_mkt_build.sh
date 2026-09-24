#!/bin/zsh
# M-022 v2: pull index benchmarks, then build every non-US market dataset sequentially (one process at a time: memory). Marker state/MKT_DATASET_DONE.
cd "$(dirname "$0")/.."; export PYTHONWARNINGS=ignore HOME="${HOME:-/Users/$(id -un)}" PATH=/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin
PY=/Library/Frameworks/Python.framework/Versions/3.13/bin/python3
echo "$(date '+%F %T') start"; "$PY" code/pull_indices.py || echo "index pull failed (idx features NaN)"
for M in "China" "Japan" "India" "Hong Kong" "Taiwan" "Korea" "Canada" "Australia" "UK" "Singapore" "Germany" "France" "Switzerland" "Netherlands" "Italy" "Spain" "Sweden" "Denmark" "Norway" "Poland" "Finland"; do
  SLUG=$(echo "$M" | tr 'A-Z ' 'a-z_'); if [ -f "data/mkt/dataset_${SLUG}.parquet" ] && [ "${FORCE:-0}" != "1" ]; then echo "skip $M"; continue; fi
  MARKET="$M" "$PY" code/build_dataset_mkt.py || echo "$(date '+%F %T') FAILED $M"
done
echo "$(date '+%F %T') all builds done" > state/MKT_DATASET_DONE; launchctl remove com.digant.m022.mktbuild 2>/dev/null
