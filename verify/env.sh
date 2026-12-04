# Shared settings for the verification runs (source this; WSL/Linux).
export HC_WORK=${HC_WORK:-$HOME/hc_verify}
export HC_BIN=${HC_BIN:-$HOME/clio-core/build/bin}
export HC_PY=${HC_PY:-$HOME/micromamba/envs/clio/bin/python3}
export HC_HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export HC_RECORD=23168228
export LD_LIBRARY_PATH=$HC_BIN:$LD_LIBRARY_PATH
export PYTHONPATH=$HC_BIN:$HC_WORK/pydeps:$HC_HERE:$PYTHONPATH
export CLIO_SERVER_CONF=$HC_WORK/clio_config.yaml
export CLIO_BIND_ADDR=127.0.0.1 CLIO_PORT=10500
export CAE_DATAVERSE_CACHE=$HC_WORK/cae_cache
export CLIO_CAE_TELEMETRY=$HC_WORK/telemetry.jsonl
export CAE_HTTP_PROGRESS_S=30

hc_url() { echo "https://zenodo.org/records/$HC_RECORD/files/$1.zip?download=1"; }

# The 42 sessions (Table 5 of the paper), oldest first.
HC_SESSIONS="20230714 20230715 20230717 20230721 20230723 20230724 20230725 20230727
20230811 20230830 20230901 20230902 20230904 20230908 20230909 20230910 20230912
20230924 20230928 20230929 20231001 20231004 20231005 20231006 20231008 20231009
20231011 20231013 20231015 20231016 20231018 20231105 20231118 20231119 20231127
20231211 20231229 20231230 20231231 20240108 20240109 20240113"

# One-transfer OMNI: the .h5 and .mat members, and inside the .h5 only the
# time vectors and engineering-unit channels the paper's claims rest on
# (24 of 49 datasets; the six precordial leads and the native-unit copies
# are left out).
hc_omni() {  # $1 = date, $2 = output file
  cat > "$2" <<YAML
name: para_handcycling_verify_$1
transfers:
  - src: $(hc_url $1)
    dst: iowarp::handcycling/$1
    format: hdf5
    dataset_filter:
      include_patterns:
        - "*.zip/*.h5"
        - "*.zip/*.mat"
        - "hdf5:*/t"
        - "hdf5:*/vEng"
      exclude_patterns:
        - "hdf5:*/v[1-6]/*"
YAML
}

hc_write_config() {  # $1 = tier: ram|file
  local storage
  if [ "$1" = file ]; then
    mkdir -p $HC_WORK/cte
    storage="      - path: \"$HC_WORK/cte/cte_tier.dat\"
        bdev_type: \"file\"
        capacity_limit: \"32GB\"
        score: 1.0"
  else
    storage="      - path: \"ram::cte_ram_tier1\"
        bdev_type: \"ram\"
        capacity_limit: \"16GB\"
        score: 0.0"
  fi
  cat > $CLIO_SERVER_CONF <<YAML
memory:
  main_segment_size: auto
  client_data_segment_size: 2GB
  runtime_data_segment_size: 2GB
networking:
  port: 9413
  neighborhood_size: 1
logging:
  level: info
  file: $HC_WORK/logs/clio_runtime.log
runtime:
  num_threads: 1
  queue_depth: 1024
  local_sched: "default"
  heartbeat_interval: 1000
compose:
  - mod_name: clio_cte_core
    pool_name: cte_main
    pool_query: local
    pool_id: "512.0"
    targets:
      neighborhood: 1
      default_target_timeout_ms: 30000
      poll_period_ms: 5000
    storage:
$storage
    dpe:
      dpe_type: "max_bw"
  - mod_name: clio_cae_core
    pool_name: cae_main
    pool_query: local
    pool_id: "400.0"
YAML
}

hc_start_runtime() {
  mkdir -p $HC_WORK/logs
  ( $HC_BIN/clio_run start --fresh > $HC_WORK/logs/clio_run_start.out 2>&1 & echo $! > $HC_WORK/runtime.pid )
  for i in $(seq 1 90); do
    sleep 1
    if $HC_BIN/clio_run status > $HC_WORK/logs/status.out 2>&1; then echo "runtime up after ${i}s"; return 0; fi
  done
  echo "runtime did not come up"; tail -5 $HC_WORK/logs/clio_run_start.out; return 1
}

hc_stop_runtime() {
  $HC_BIN/clio_run stop > $HC_WORK/logs/stop.out 2>&1; sleep 3
  kill $(cat $HC_WORK/runtime.pid 2>/dev/null) 2>/dev/null; true
}
