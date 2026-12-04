#!/bin/bash
# For each session, verify the paper's claims twice and time both:
#   baseline: curl the zip, extract the .h5, read with h5py
#   clio:     clio_cae (OMNI) ingests the session into CTE, read from CTE
# The order alternates from session to session so that network drift does not
# favour one path. Resumable: a session with both result files is skipped.
#   usage: run_pair.sh [tier=file] [sessions...]
source "$(dirname "$0")/env.sh"
TIER=${1:-file}; shift
SESSIONS=${*:-$HC_SESSIONS}
RES=$HC_HERE/results
mkdir -p $HC_WORK/base $HC_WORK/omni $HC_WORK/logs $RES/h5 $RES/cte $RES/mat_h5 $RES/mat_cte
LOG=$HC_WORK/logs/run_pair.log
now() { date +%s.%N; }
el()  { echo "$2 - $1" | bc -l; }

ensure_runtime() {
  if ! $HC_BIN/clio_run status > /dev/null 2>&1; then
    echo "[runtime] starting ($TIER tier)" | tee -a $LOG
    hc_write_config $TIER
    hc_start_runtime | tee -a $LOG
  fi
}

baseline() {
  local D=$1 zip=$HC_WORK/base/$1.zip
  rm -rf $zip $HC_WORK/base/$D
  local t0=$(now)
  curl -sS -L --fail --retry 5 --retry-delay 10 -o $zip "$(hc_url $D)"; local rc=$?
  local t1=$(now)
  if [ $rc -ne 0 ]; then echo "[baseline] $D curl rc=$rc" | tee -a $LOG; return 1; fi
  local bytes=$(stat -c %s $zip)
  $HC_PY $HC_HERE/verify_session.py --mode h5 --date $D --zip $zip --workdir $HC_WORK/base \
     --out $RES/h5/$D.json --matdir $RES/mat_h5 \
     --extra fetch_s=$(el $t0 $t1) fetch_bytes=$bytes 2>&1 | tee -a $LOG
  local rc2=${PIPESTATUS[0]}
  local t2=$(now)
  echo "[baseline] $D fetch $(el $t0 $t1) s ($bytes B) total $(el $t0 $t2) s rc=$rc2" | tee -a $LOG
  rm -rf $zip $HC_WORK/base/$D
  return $rc2
}

clio() {
  local D=$1
  ensure_runtime
  rm -rf $CAE_DATAVERSE_CACHE/web_zenodo.org_records_${HC_RECORD}_files_$D.zip
  hc_omni $D $HC_WORK/omni/$D.yaml
  local before=$(grep -c "/$D.h5" $CLIO_CAE_TELEMETRY 2>/dev/null); before=${before:-0}
  local t0=$(now)
  timeout 7200 $HC_BIN/clio_cae $HC_WORK/omni/$D.yaml > $HC_WORK/logs/clio_cae_$D.log 2>&1; local rc=$?
  # assimilation is scheduled asynchronously: wait for this session's record
  for i in $(seq 1 600); do
    local n=$(grep -c "/$D.h5" $CLIO_CAE_TELEMETRY 2>/dev/null); n=${n:-0}
    [ "$n" -gt "$before" ] && break; sleep 0.5
  done
  local t1=$(now)
  if [ $rc -ne 0 ]; then echo "[clio] $D clio_cae rc=$rc" | tee -a $LOG; return 1; fi
  local tele=$(grep "/$D.h5" $CLIO_CAE_TELEMETRY | tail -1)
  local assim_ms=$(echo "$tele" | sed -n 's/.*"total_ms":\([0-9.]*\).*/\1/p')
  local disc=$(echo "$tele" | sed -n 's/.*"datasets_discovered":\([0-9]*\).*/\1/p')
  local filt=$(echo "$tele" | sed -n 's/.*"datasets_filtered":\([0-9]*\).*/\1/p')
  local err=$(echo "$tele" | sed -n 's/.*"error_code":\(-\{0,1\}[0-9]*\).*/\1/p')
  local staged=$(sed 's/\x1b\[[0-9;]*m//g' $HC_WORK/logs/clio_run_start.out | grep -a "DataverseFileAssimilator: staged" | tail -1)
  local stage_s=$(echo "$staged" | sed -n 's/.* in \([0-9.]*\) s.*/\1/p')
  local recv=$(echo "$staged" | sed -n 's/.*requests, \([0-9]*\) bytes received.*/\1/p')
  local nreq=$(echo "$staged" | sed -n 's/.*with \([0-9]*\) HTTP requests.*/\1/p')
  $HC_PY $HC_HERE/verify_session.py --mode cte --date $D \
     --out $RES/cte/$D.json --matdir $RES/mat_cte \
     --extra ingest_s=$(el $t0 $t1) stage_s=${stage_s:-nan} fetch_bytes=${recv:-nan} http_requests=${nreq:-nan} \
             assimilate_ms=${assim_ms:-nan} datasets_discovered=${disc:-nan} datasets_filtered=${filt:-nan} \
             cae_error_code=${err:-nan} 2>&1 | grep -v -a "INFO" | tee -a $LOG
  local rc2=${PIPESTATUS[0]}
  local t2=$(now)
  echo "[clio] $D ingest $(el $t0 $t1) s (stage ${stage_s}s, ${recv} B, ${nreq} req, assimilate ${assim_ms} ms) total $(el $t0 $t2) s rc=$rc2" | tee -a $LOG
  return $rc2
}

i=0
for D in $SESSIONS; do
  i=$((i+1))
  if [ -s $RES/h5/$D.json ] && [ -s $RES/cte/$D.json ]; then echo "[skip] $D done" | tee -a $LOG; continue; fi
  echo "=== $D ($i) $(date +%T)" | tee -a $LOG
  if [ $((i % 2)) -eq 1 ]; then first=baseline; second=clio; else first=clio; second=baseline; fi
  [ -s $RES/h5/$D.json ] && { first=clio; second=true; }
  [ -s $RES/cte/$D.json ] && { first=baseline; second=true; }
  echo "order: $first $second" >> $LOG
  $first $D || echo "[fail] $first $D" | tee -a $LOG
  [ "$second" = true ] || $second $D || echo "[fail] $second $D" | tee -a $LOG
done
echo "=== finished $(date +%T)" | tee -a $LOG
