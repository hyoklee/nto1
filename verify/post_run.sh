#!/bin/bash
# After run_pair.sh: rerun the failed session, put every session back into a
# fresh CTE from the files CAE already staged (no download), then re-run the
# checks on local data from both sides.
source "$(dirname "$0")/env.sh"
RES=$HC_HERE/results
LOG=$HC_WORK/logs/post_run.log; : > $LOG
now() { date +%s.%N; }
hc_stop_runtime 2>/dev/null
rm -f $RES/h5/20230901.json $RES/cte/20230901.json
bash $HC_HERE/run_pair.sh file 20230901 2>&1 | grep -a -v INFO | tee -a $LOG
$HC_BIN/clio_run status > /dev/null 2>&1 || { hc_write_config file; hc_start_runtime | tee -a $LOG; }
echo -e "date\treingest_s\tassimilate_ms\thttp_requests\tbytes_received" > $RES/reingest.tsv
for D in $HC_SESSIONS; do
  [ $D = 20230901 ] && continue
  hc_omni $D $HC_WORK/omni/$D.yaml
  before=$(grep -c "/$D.h5" $CLIO_CAE_TELEMETRY 2>/dev/null); before=${before:-0}
  t0=$(now)
  timeout 3600 $HC_BIN/clio_cae $HC_WORK/omni/$D.yaml > $HC_WORK/logs/reingest_$D.log 2>&1
  for i in $(seq 1 600); do
    n=$(grep -c "/$D.h5" $CLIO_CAE_TELEMETRY 2>/dev/null); n=${n:-0}
    [ "$n" -gt "$before" ] && break; sleep 0.2
  done
  t1=$(now)
  ms=$(grep "/$D.h5" $CLIO_CAE_TELEMETRY | tail -1 | sed -n 's/.*"total_ms":\([0-9.]*\).*/\1/p')
  staged=$(sed 's/\x1b\[[0-9;]*m//g' $HC_WORK/logs/clio_run_start.out | grep -a "DataverseFileAssimilator: staged" | tail -1)
  nreq=$(echo "$staged" | sed -n 's/.*with \([0-9]*\) HTTP requests.*/\1/p')
  recv=$(echo "$staged" | sed -n 's/.*requests, \([0-9]*\) bytes received.*/\1/p')
  echo -e "$D\t$(echo "$t1 - $t0" | bc -l)\t$ms\t$nreq\t$recv" | tee -a $RES/reingest.tsv
done
bash $HC_HERE/reanalyze.sh 2>&1 | tee -a $LOG
ls -la $HC_WORK/cte | tee -a $LOG
hc_stop_runtime
echo "=== post_run finished $(date +%T)" | tee -a $LOG
