#!/bin/bash
# Copy the small run records out of the working directory ($HC_WORK) into the
# repository, and save the metadata records of the paper and the dataset.
source "$(dirname "$0")/env.sh"
REPO=$(cd $HC_HERE/.. && pwd)
mkdir -p $REPO/raw/function $REPO/verify/results/logs $REPO/cae/handcycling

# the scripts the authors ship in function.zip (Zenodo record, CC BY 4.0)
cp $HC_WORK/func/function.zip/function/*.m $REPO/raw/function/ 2>/dev/null
ls -la $HC_WORK/func/function.zip/function/ 2>/dev/null

# runtime config and one generated OMNI, as used by the runs
cp $CLIO_SERVER_CONF $REPO/cae/handcycling/clio_config_file_tier.yaml
cp $HC_WORK/omni/20231231.yaml $REPO/cae/handcycling/verify_20231231_omni.yaml
cp $CLIO_CAE_TELEMETRY $REPO/verify/results/telemetry.jsonl
du -sh $HC_WORK/logs; ls -la $HC_WORK/logs | head -40
for f in run_pair.log post_run.log aggregate.out investigate.out investigate_hr.out; do
  [ -f $HC_WORK/logs/$f ] && sed 's/\x1b\[[0-9;]*m//g' $HC_WORK/logs/$f > $REPO/verify/results/logs/$f
done

# metadata records
curl -sS -m 60 "https://zenodo.org/api/records/$HC_RECORD" -o $REPO/raw/zenodo_$HC_RECORD.json
curl -sS -m 60 "https://api.crossref.org/works/10.1038/s41597-026-08691-1" -o $REPO/raw/crossref_10.1038_s41597-026-08691-1.json
ls -la $REPO/raw

# HDF5 structure of two sessions (the smallest, and the one without SpO2)
for D in 20231231 20230901; do
  $HC_PY - "$CAE_DATAVERSE_CACHE/web_zenodo.org_records_${HC_RECORD}_files_$D.zip/$D.zip/$D/$D.h5" > $REPO/raw/h5_structure_$D.txt <<'PY'
import sys, h5py
f = h5py.File(sys.argv[1], "r")
print("file:", sys.argv[1].split("/")[-1])
for k, v in f.attrs.items():
    print("root attribute %s = %r" % (k, v))
def show(name, obj):
    if isinstance(obj, h5py.Dataset):
        print("/%-60s %-8s shape=%s chunks=%s compression=%s attrs=%s" % (
            name, obj.dtype, obj.shape, obj.chunks, obj.compression, dict(obj.attrs)))
    elif len(obj.attrs):
        print("/%-60s group attrs=%s" % (name, dict(obj.attrs)))
f.visititems(show)
PY
  wc -l $REPO/raw/h5_structure_$D.txt
done

# environment of the runs
{
  echo "date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "kernel: $(uname -sr)"
  echo "distro: $(. /etc/os-release; echo $PRETTY_NAME)"
  echo "cpu: $(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2 | sed 's/^ //') x $(nproc)"
  echo "memory: $(free -g | awk '/^Mem/{print $2}') GB"
  echo "clio-core: $(git -C $HOME/clio-core rev-parse --abbrev-ref HEAD) $(git -C $HOME/clio-core rev-parse --short HEAD) $(git -C $HOME/clio-core log -1 --format=%cs)"
  echo "python: $($HC_PY --version 2>&1)"
  $HC_PY -c "import numpy, h5py, scipy; print('numpy', numpy.__version__, 'h5py', h5py.__version__, 'hdf5', h5py.version.hdf5_version, 'scipy', scipy.__version__)"
  echo "curl: $(curl --version | head -1)"
  echo "work dir: $(du -sh $HC_WORK | cut -f1) total; cae_cache $(du -sh $CAE_DATAVERSE_CACHE | cut -f1); cte $(du -sh $HC_WORK/cte | cut -f1)"
} | tee $REPO/verify/results/environment.txt
