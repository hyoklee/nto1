#!/usr/bin/env python3
"""Per-session checks of the para-handcycling dataset against the paper.

The same checks run on arrays loaded one of two ways:

  --mode h5    plain files: the session zip downloaded with curl, the .h5
               member extracted and read with h5py (no clio-core involved)
  --mode cte   clio-core: the session was ingested with CAE (clio_cae + OMNI)
               and the arrays are read back from CTE tags

Output: one JSON per session with the metrics, a SHA-256 per loaded array
(so the two paths can be compared bit for bit) and the time spent in each
step.
"""
import argparse
import hashlib
import io
import json
import math
import os
import re
import sys
import time
import zipfile

import numpy as np
from scipy import signal

CHUNK = 1536 * 1024  # CAE's HDF5 assimilator stores datasets as 1.5 MB blobs

GROUPS = {
    "ELECTROCARDIOGRAM_8_CH": ("ecg", {"l1", "l2"}),
    "ECG_LEAD_OFF_8_CH": ("lo", {"la", "ll", "ra"}),
    "RESPIRATION_3_CH": ("resp", {"abd", "trx", "xif"}),
    "SPO2": ("spo2", {"spo2_eng", "spo2_perfusion_eng", "spo2_quality_eng",
                      "spo2_status_eng"}),
    "TEMPERATURE": ("temp", {"0"}),
    "ACCELEROMETER_3D": ("acc", {"x", "y", "z"}),
}
NOMINAL_FS = {"ecg": 500.0, "lo": 1.0, "resp": 50.0, "spo2": 1.0,
              "temp": 1.0, "acc": 100.0}


def classify(path):
    """'/GROUP/<device>/<channel>/vEng' or '/GROUP/<device>/t' -> key or None."""
    parts = path.strip("/").split("/")
    if len(parts) < 3 or parts[0] not in GROUPS:
        return None
    short, channels = GROUPS[parts[0]]
    dev = parts[1]
    rest = parts[2:]
    prefix = "%s@%s" % (short, dev) if short == "temp" else short
    if rest == ["t"]:
        return prefix + "/t"
    if len(rest) == 2 and rest[1] == "vEng" and rest[0] in channels:
        return prefix + "/" + rest[0]
    return None


# ---------------------------------------------------------------- loaders
def load_h5(h5_path):
    import h5py
    arrays, names = {}, []
    with h5py.File(h5_path, "r") as f:
        def visit(name, obj):
            if isinstance(obj, h5py.Dataset):
                names.append("/" + name)
        f.visititems(visit)
        for n in names:
            key = classify(n)
            if key:
                arrays[key] = f[n][()].ravel()
        root_attrs = {k: str(v) for k, v in f.attrs.items()}
    return arrays, {"datasets_in_file": len(names), "root_attrs": root_attrs}


def _cte_read(cte, tag_name, nbytes, pool):
    tag = cte.Tag(tag_name)
    nchunks = max(1, (nbytes + CHUNK - 1) // CHUNK)
    sizes = [min(CHUNK, nbytes - i * CHUNK) for i in range(nchunks)]
    if pool is None or nchunks == 1:
        parts = [tag.GetBlob("chunk_%d" % i, sizes[i], 0) for i in range(nchunks)]
    else:
        parts = list(pool.map(
            lambda i: tag.GetBlob("chunk_%d" % i, sizes[i], 0), range(nchunks)))
    return b"".join(parts)


def load_cte(date, threads):
    import clio_cte_core_ext as cte
    if not cte.clio_init(cte.RuntimeMode.kClient, False):
        raise RuntimeError("clio_init failed")
    if not cte.initialize_cte(os.environ["CLIO_SERVER_CONF"],
                              cte.PoolQuery.Dynamic()):
        raise RuntimeError("initialize_cte failed")
    client = cte.get_cte_client()
    prefix = "handcycling/%s/" % date
    tags = [str(t) for t in client.TagQuery(prefix + ".*")]
    pool = None
    if threads > 1:
        from concurrent.futures import ThreadPoolExecutor
        pool = ThreadPoolExecutor(threads)
    arrays, mats, n_h5_tags = {}, {}, 0
    for name in tags:
        if name.endswith(".mat"):
            tag = cte.Tag(name)
            d = tag.GetBlob("description", tag.GetBlobSize("description"), 0).decode()
            size = int(re.search(r"size=(\d+)", d).group(1))
            mats[name.rsplit("/", 1)[1]] = _cte_read(cte, name, size, None)
            continue
        m = re.search(r"\.h5(/.+)$", name)
        if not m:
            continue
        n_h5_tags += 1
        key = classify(m.group(1))
        if not key:
            continue
        tag = cte.Tag(name)
        d = tag.GetBlob("description", tag.GetBlobSize("description"), 0).decode()
        dm = re.match(r"tensor<(\w+),\s*([\d,\s]+)>", d)
        dtype = np.dtype(dm.group(1))
        count = int(np.prod([int(x) for x in dm.group(2).split(",")]))
        raw = _cte_read(cte, name, count * dtype.itemsize, pool)
        arrays[key] = np.frombuffer(raw, dtype=dtype)
    if pool:
        pool.shutdown()
    return arrays, {"cte_dataset_tags": n_h5_tags, "cte_tags": len(tags)}, mats


# ----------------------------------------------------------------- checks
def tstats(t, fs_nom):
    t = t.astype(np.int64)
    dt = np.diff(t)
    span = (int(t[-1]) - int(t[0])) / 1000.0
    med = float(np.median(dt))
    big = dt > 1.5 * med
    expected = int(round(span * fs_nom)) + 1
    return {
        "n": int(t.size), "t0_ms": int(t[0]), "t1_ms": int(t[-1]),
        "span_s": span, "dt_median_ms": med,
        "dt_min_ms": float(dt.min()), "dt_max_ms": float(dt.max()),
        "fs_est_hz": (t.size - 1) / span if span > 0 else None,
        "n_nonmonotonic": int((dt <= 0).sum()),
        "n_gaps": int(big.sum()),
        "gap_extra_s": float((dt[big] - med).sum() / 1000.0),
        "expected_n_at_nominal": expected,
        "missing_vs_nominal": expected - int(t.size),
    }


def vstats(x):
    x = np.asarray(x, dtype=np.float64)
    fin = np.isfinite(x)
    n_bad = int(x.size - fin.sum())
    if n_bad:
        x = x[fin]
    if x.size == 0:
        return {"n": 0, "n_nonfinite": n_bad}
    return {"n": int(x.size), "n_nonfinite": n_bad, "mean": float(x.mean()),
            "std": float(x.std()), "min": float(x.min()), "max": float(x.max()),
            "sum": float(x.sum()), "sumsq": float(np.square(x).sum())}


def hr_per_minute(l2, zero_phase):
    """hr.m: 60 s windows of 30000 samples, 2nd-order Butterworth 4-20 Hz,
    peaks above 0.37 at least 150 samples apart; HR = peaks per window.
    hr.m filters each window in one pass (`filter`); the paper describes
    zero-phase filtering, which is `zero_phase=True`."""
    b, a = signal.butter(2, [4.0, 20.0], btype="bandpass", fs=500.0)
    nw = l2.size // 30000
    out = np.empty(nw, dtype=np.int32)
    for i in range(nw):
        s = l2[i * 30000:(i + 1) * 30000].astype(np.float64)
        y = signal.filtfilt(b, a, s) if zero_phase else signal.lfilter(b, a, s)
        peaks, _ = signal.find_peaks(y, height=0.37, distance=150)
        out[i] = peaks.size
    return out


def rr_per_minute(resp_sum):
    """Breaths per 60 s window of the summed respiration belts. The paper
    gives no parameters, so this is an independent estimate: zero-phase
    0.1-1 Hz band-pass, peaks at least 1 s apart with a prominence above
    0.3 of the window's standard deviation."""
    b, a = signal.butter(2, [0.1, 1.0], btype="bandpass", fs=50.0)
    y = signal.filtfilt(b, a, resp_sum.astype(np.float64))
    nw = y.size // 3000
    out = np.empty(nw, dtype=np.int32)
    for i in range(nw):
        w = y[i * 3000:(i + 1) * 3000]
        sd = w.std()
        if sd <= 0:
            out[i] = 0
            continue
        peaks, _ = signal.find_peaks(w, distance=50, prominence=0.3 * sd)
        out[i] = peaks.size
    return out


def minute_means(t_ms, x, t0_ms, n_min):
    """Mean of x in each 60 s bin counted from t0_ms (NaN for empty bins)."""
    idx = ((t_ms.astype(np.int64) - t0_ms) // 60000).astype(np.int64)
    ok = (idx >= 0) & (idx < n_min) & np.isfinite(x)
    sums = np.bincount(idx[ok], weights=np.asarray(x, np.float64)[ok], minlength=n_min)
    cnt = np.bincount(idx[ok], minlength=n_min)
    with np.errstate(invalid="ignore", divide="ignore"):
        m = sums / cnt
    return [None if not np.isfinite(v) else float(v) for v in m]


def compute(arrays):
    out = {"time": {}, "values": {}}
    temp_devs = sorted({k.split("/")[0] for k in arrays if k.startswith("temp@")})
    out["temp_devices"] = [d.split("@")[1] for d in temp_devs]

    for mod in ("ecg", "lo", "resp", "spo2", "acc"):
        if mod + "/t" in arrays:
            out["time"][mod] = tstats(arrays[mod + "/t"], NOMINAL_FS[mod])
    for i, d in enumerate(temp_devs):
        out["time"]["temp%d" % (i + 1)] = tstats(arrays[d + "/t"], NOMINAL_FS["temp"])

    for key, arr in arrays.items():
        if key.endswith("/t"):
            continue
        name = key
        if key.startswith("temp@"):
            name = "temp/t%d" % (temp_devs.index(key.split("/")[0]) + 1)
        out["values"][name] = vstats(arr)

    # start/end alignment across modalities
    starts = {m: v["t0_ms"] for m, v in out["time"].items()}
    ends = {m: v["t1_ms"] for m, v in out["time"].items()}
    out["sync"] = {"start_spread_s": (max(starts.values()) - min(starts.values())) / 1000.0,
                   "end_spread_s": (max(ends.values()) - min(ends.values())) / 1000.0}

    # heart rate, respiration rate, PRQ
    l2 = arrays["ecg/l2"]
    hr = hr_per_minute(l2, zero_phase=False)
    hr_zp = hr_per_minute(l2, zero_phase=True)
    resp_sum = (arrays["resp/abd"].astype(np.float64) + arrays["resp/trx"]
                + arrays["resp/xif"])
    rr = rr_per_minute(resp_sum)
    n = min(hr.size, rr.size)
    out["hr_per_min"] = hr.tolist()
    out["hr_zero_phase_per_min"] = hr_zp.tolist()
    out["rr_per_min"] = rr.tolist()

    t0 = out["time"]["ecg"]["t0_ms"]
    # per-minute series of the slow channels on the HR time base
    out["missing_modalities"] = [m for m in ("ecg", "lo", "resp", "spo2", "acc") if m + "/t" not in arrays]
    if "spo2/t" in arrays:
        out["spo2_per_min"] = minute_means(arrays["spo2/t"], arrays["spo2/spo2_eng"], t0, n)
    out["accz_per_min"] = minute_means(arrays["acc/t"], arrays["acc/z"], t0, n)
    if temp_devs:
        out["t1_per_min"] = minute_means(arrays[temp_devs[0] + "/t"],
                                         arrays[temp_devs[0] + "/0"], t0, n)
    if len(temp_devs) > 1:
        out["t2_per_min"] = minute_means(arrays[temp_devs[1] + "/t"],
                                         arrays[temp_devs[1] + "/0"], t0, n)

    # SpO2 (1166 samples an hour: keep the raw series for the cleaning rules)
    out["spo2_raw"] = {k: (arrays["spo2/" + k].astype(np.int64).tolist() if "spo2/" + k in arrays else [])
                       for k in ("spo2_eng", "spo2_perfusion_eng",
                                 "spo2_quality_eng", "spo2_status_eng")}

    # temperature
    if len(temp_devs) > 1:
        a = arrays[temp_devs[0] + "/0"].astype(np.float64)
        b = arrays[temp_devs[1] + "/0"].astype(np.float64)
        ta = arrays[temp_devs[0] + "/t"]
        tb = arrays[temp_devs[1] + "/t"]
        m = min(a.size, b.size)
        diff = a[:m] - b[:m]
        ok = np.isfinite(diff)
        in_range = (a >= 34.0) & (a <= 42.0)
        both = ok & (a[:m] >= 34.0) & (a[:m] <= 42.0) & (b[:m] >= 0.0) & (b[:m] <= 60.0)
        out["temperature"] = {
            "same_timebase": bool(a.size == b.size and np.array_equal(ta[:m], tb[:m])),
            "t1_frac_in_34_42": float(in_range.mean()),
            "t1_frac_below_34": float((a < 34.0).mean()),
            "t1_frac_above_42": float((a > 42.0).mean()),
            "t2_frac_in_0_60": float(((b >= 0.0) & (b <= 60.0)).mean()),
            "max_abs_t1_minus_t2": float(np.abs(diff[ok]).max()) if ok.any() else None,
            "mean_t1_minus_t2": float(diff[ok].mean()) if ok.any() else None,
            "max_abs_t1_minus_t2_plausible": float(np.abs(diff[both]).max()) if both.any() else None,
            "t1_in_range_stats": vstats(a[in_range]),
        }
    return out


def digests(arrays):
    return {k: hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()
            for k, v in sorted(arrays.items())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["h5", "cte"], required=True)
    ap.add_argument("--date", required=True)
    ap.add_argument("--zip", help="h5 mode: the downloaded session zip")
    ap.add_argument("--h5", help="h5 mode: an already extracted .h5 (skips the zip)")
    ap.add_argument("--workdir", help="h5 mode: where to extract the .h5")
    ap.add_argument("--threads", type=int, default=8, help="cte mode: chunk readers")
    ap.add_argument("--out", required=True)
    ap.add_argument("--matdir", help="where to save Variable.mat / PRQ.mat")
    ap.add_argument("--extra", nargs="*", default=[], help="key=value timings to record")
    args = ap.parse_args()

    timing, info, mats = {}, {}, {}
    for kv in args.extra:
        k, v = kv.split("=", 1)
        try:
            timing[k] = float(v)
        except ValueError:
            info[k] = v

    if args.mode == "h5":
        h5_path = args.h5
        if not h5_path:
            t = time.perf_counter()
            with zipfile.ZipFile(args.zip) as z:
                members = z.namelist()
                info["zip_members"] = members
                for m in members:
                    if m.endswith(".mat"):
                        mats[os.path.basename(m)] = z.read(m)
                h5_member = [m for m in members if m.endswith(".h5")][0]
                h5_path = z.extract(h5_member, args.workdir)
            timing["extract_s"] = time.perf_counter() - t
            info["h5_bytes"] = os.path.getsize(h5_path)
        t = time.perf_counter()
        arrays, linfo = load_h5(h5_path)
        timing["load_s"] = time.perf_counter() - t
    else:
        t = time.perf_counter()
        arrays, linfo, mats = load_cte(args.date, args.threads)
        timing["load_s"] = time.perf_counter() - t
    info.update(linfo)
    info["loaded_arrays"] = len(arrays)
    info["loaded_bytes"] = int(sum(a.nbytes for a in arrays.values()))
    info["dtypes"] = {k: str(v.dtype) for k, v in sorted(arrays.items())}

    t = time.perf_counter()
    metrics = compute(arrays)
    timing["compute_s"] = time.perf_counter() - t
    t = time.perf_counter()
    dig = digests(arrays)
    timing["digest_s"] = time.perf_counter() - t

    if args.matdir:
        os.makedirs(args.matdir, exist_ok=True)
        for name, data in mats.items():
            with open(os.path.join(args.matdir, "%s_%s" % (args.date, name)), "wb") as f:
                f.write(data)
    info["mat_sha256"] = {k: hashlib.sha256(v).hexdigest() for k, v in sorted(mats.items())}

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump({"date": args.date, "mode": args.mode, "timing": timing,
                   "info": info, "digests": dig, "metrics": metrics}, f)
    print("%s %s: %d arrays, %.1f MB, load %.2f s, compute %.2f s" % (
        args.mode, args.date, len(arrays), info["loaded_bytes"] / 1e6,
        timing["load_s"], timing["compute_s"]))


if __name__ == "__main__":
    main()
