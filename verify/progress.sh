#!/bin/bash
# Progress and data volumes of run_pair.sh so far.
L=~/hc_verify/logs/run_pair.log
date +%T
echo "clio done: $(grep -a -c '^\[clio\].*rc=0' $L)  baseline done: $(grep -a -c '^\[baseline\].*rc=0' $L)"
grep -a -E '^\[fail\]|rc=[1-9]' $L | tail -3
grep -a '^\[baseline\]' $L | sed -n 's/.*(\([0-9]*\) B).*/\1/p' | awk '{s+=$1} END {printf "zips fetched by curl: %d, %.2f GB\n", NR, s/1e9}'
grep -a '^cte ' $L | awk '{n++; s+=$5} END {printf "sessions read back from CTE: %d, %.2f GB of arrays\n", n, s/1e3}'
du -sh ~/hc_verify/cae_cache ~/hc_verify/cte 2>/dev/null
grep -a -E '^===' $L | tail -1
