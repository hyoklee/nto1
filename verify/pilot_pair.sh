#!/bin/bash
# Pilot: one session through both paths; leaves the runtime up for inspection.
source "$(dirname "$0")/env.sh"
D=${1:-20231231}
rm -f $HC_HERE/results/h5/$D.json $HC_HERE/results/cte/$D.json
bash $HC_HERE/run_pair.sh file $D
ls -la $HC_HERE/results/h5 $HC_HERE/results/cte
$HC_PY - <<PY
import json
a=json.load(open("$HC_HERE/results/h5/$D.json")); b=json.load(open("$HC_HERE/results/cte/$D.json"))
print("digests equal:", a["digests"]==b["digests"], len(a["digests"]))
print("metrics equal:", a["metrics"]==b["metrics"])
print("mat equal:", a["info"]["mat_sha256"]==b["info"]["mat_sha256"], a["info"]["mat_sha256"])
print("h5 timing:", a["timing"]); print("cte timing:", b["timing"])
print("info h5:", {k:v for k,v in a["info"].items() if k not in ("dtypes",)})
print("info cte:", {k:v for k,v in b["info"].items() if k not in ("dtypes",)})
m=a["metrics"]
for k,v in m["time"].items(): print(k, v)
for k,v in m["values"].items(): print(k, {x:(round(y,4) if isinstance(y,float) else y) for x,y in v.items() if x not in("sum","sumsq")})
print("sync", m["sync"]); print("temp", m.get("temperature"))
import numpy as np
for k in ("hr_per_min","hr_zero_phase_per_min","rr_per_min"):
    x=np.array(m[k]); print(k, len(x), x.min(), round(x.mean(),2), x.max(), x[:20].tolist())
import collections
for k,v in m["spo2_raw"].items(): print(k, collections.Counter(v).most_common(8))
PY
