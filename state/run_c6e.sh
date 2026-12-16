#!/bin/zsh
# C6e: one seed-7 fit with corrected earnings inputs, then the evaluation; waits out the blackout windows.
cd "$(dirname "$0")/.."; export MallocLargeCache=0
blackout() { local hm=$(date +%H%M); [[ $hm -ge 2040 && $hm -lt 2130 ]] || [[ $hm -ge 2300 || $hm -lt 0045 ]] || [[ $hm -ge 0415 && $hm -lt 0915 ]]; }
while blackout; do sleep 120; done
CIK_FIX=1 python3 ../sp500-dashboard/ops/serial_job.py --name reval2-L2_M022 --max-wait 240 -- python3 code/retrain_q_m022.py fit 7
python3 ../sp500-dashboard/ops/serial_job.py --name reval2-L2_M022 --max-wait 240 -- python3 code/retrain_q_m022.py cikfix
echo "C6E DONE $(date '+%F %T')"
