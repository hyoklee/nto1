#!/bin/bash
# Re-run the checks on data that is already local, with no download:
#   h5:  h5py on the .h5 files CAE staged in its cache
#   cte: read back from CTE (the runtime of run_pair.sh must still be up)
# The order alternates per session. Run after run_pair.sh.
source "$(dirname "$0")/env.sh"
RES=$HC_HERE/results
mkdir -p $RES/re_h5 $RES/re_cte
LOG=$HC_WORK/logs/reanalyze.log; : > $LOG
$HC_BIN/clio_run status > /dev/null 2>&1 || { echo "runtime is not up"; exit 1; }
i=0
for D in ${*:-$HC_SESSIONS}; do
  i=$((i+1))
  H5=$CAE_DATAVERSE_CACHE/web_zenodo.org_records_${HC_RECORD}_files_$D.zip/$D.zip/$D/$D.h5
  [ -s $H5 ] || { echo "[skip] $D no staged h5" | tee -a $LOG; continue; }
  a="$HC_PY $HC_HERE/verify_session.py --mode h5 --date $D --h5 $H5 --out $RES/re_h5/$D.json"
  b="$HC_PY $HC_HERE/verify_session.py --mode cte --date $D --out $RES/re_cte/$D.json"
  if [ $((i % 2)) -eq 1 ]; then $a 2>&1 | tee -a $LOG; $b 2>&1 | grep -a -v INFO | tee -a $LOG
  else $b 2>&1 | grep -a -v INFO | tee -a $LOG; $a 2>&1 | tee -a $LOG; fi
done
echo "=== finished $(date +%T)" | tee -a $LOG
