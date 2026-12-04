#!/bin/bash
# Pilot: ingest one session with the chosen tier and print the CTE layout.
source "$(dirname "$0")/env.sh"
D=${1:-20231231}; TIER=${2:-file}
mkdir -p $HC_WORK/omni $HC_WORK/logs
exec > >(tee $HC_WORK/logs/pilot_explore.log) 2>&1
hc_write_config $TIER
hc_omni $D $HC_WORK/omni/$D.yaml
rm -f $CLIO_CAE_TELEMETRY
hc_start_runtime || exit 1
t0=$(date +%s.%N)
timeout 1800 $HC_BIN/clio_cae $HC_WORK/omni/$D.yaml; rc=$?
t1=$(date +%s.%N)
echo "clio_cae rc=$rc wall=$(echo "$t1 - $t0" | bc) s"
for i in $(seq 1 30); do [ -s $CLIO_CAE_TELEMETRY ] && break; sleep 1; done
cat $CLIO_CAE_TELEMETRY
grep -aE "staged|ingested|Filtered|assimilated|selected" $HC_WORK/logs/clio_run_start.out | sed 's/\x1b\[[0-9;]*m//g' | sed 's/^.*INFO [0-9]* //' | tail -12
echo "=== explore"
$HC_PY $HC_HERE/explore_cte.py $D
echo "explore rc=$?"
ls -la $HC_WORK/cte 2>/dev/null
hc_stop_runtime
echo done
