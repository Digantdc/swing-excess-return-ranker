#!/bin/zsh
# LANE F2 runner: detached, 2 threads (a walk-forward job owns the other 6).
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 VECLIB_MAXIMUM_THREADS=2 NUMEXPR_NUM_THREADS=2
exec python3 code/f2_audit.py "$@"
