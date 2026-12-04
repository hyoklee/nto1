#!/usr/bin/env python3
"""Follow-up on what the per-session checks flagged. Reads the .h5 files CAE
staged in its cache (the same bytes that were assimilated into CTE).

  A. gaps in the time vectors: how many, how long, shared across modalities?
  B. the authors' per-minute HR (Variable.mat) against HR recomputed from
     lead II with their published hr.m and variants of it
  C. sessions whose timestamps do not fall on the date in the file name
"""
import datetime as dt
import glob
import json
import os
import sys

import h5py
import numpy as np
from scipy import signal

import mat_table

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
CACHE = os.environ["CAE_DATAVERSE_CACHE"]
BINS = [(0, 1, "<1 s"), (1, 10, "1-10 s"), (10, 60, "10-60 s"), (60, 600, "1-10 min"), (600, 1e9, ">10 min")]


def h5_path(d):
    return os.path.join(CACHE, "web_zenodo.org_records_23168228_files_%s.zip" % d, d + ".zip", d, d + ".h5")


def find(f, group, tail):
    g = f[group]
    dev = sorted(g.keys())[0]
    return g[dev][tail][()].ravel()


def gaps(t_ms, nominal_ms):
    dt_ = np.diff(t_ms)
    idx = np.nonzero(dt_ > 1.5 * nominal_ms)[0]
    extra = (dt_[idx] - nominal_ms) / 1000.0
    return idx, extra


def count_peaks(y, height, distance=150):
    kw = {"distance": distance}
    if height is not None:
        kw["height"] = height
    return signal.find_peaks(y, **kw)[0].size


def hr_variants(l2, l1):
    b, a = signal.butter(2, [4.0, 20.0], btype="bandpass", fs=500.0)
    nw = l2.size // 30000
    names = ["port", "port_neg", "l1", "adapt_p99.5x0.4", "adapt_maxx0.5", "nothresh", "filtfilt_adapt"]
    out = {n: np.zeros(nw) for n in names}
    for i in range(nw):
        s = l2[i * 30000:(i + 1) * 30000].astype(np.float64)
        y = signal.lfilter(b, a, s)
        out["port"][i] = count_peaks(y, 0.37)
        out["port_neg"][i] = count_peaks(-y, 0.37)
        y1 = signal.lfilter(b, a, l1[i * 30000:(i + 1) * 30000].astype(np.float64))
        out["l1"][i] = count_peaks(y1, 0.37)
        out["adapt_p99.5x0.4"][i] = count_peaks(y, 0.4 * np.percentile(y, 99.5))
        out["adapt_maxx0.5"][i] = count_peaks(y, 0.5 * y.max())
        out["nothresh"][i] = count_peaks(y, None)
        z = signal.filtfilt(b, a, s)
        out["filtfilt_adapt"][i] = count_peaks(z, 0.4 * np.percentile(z, 99.5))
    return out


def lag1(x):
    x = np.asarray(x, float)
    if x.size < 3 or x.std() == 0:
        return np.nan
    return float(np.corrcoef(x[:-1], x[1:])[0, 1])


def main():
    dates = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(RES, "cte", "*.json")))
    out = {"gaps": {}, "hr": {}, "dates": {}}
    gap_hist = {m: {b[2]: 0 for b in BINS} for m in ("ecg", "resp", "acc", "temp", "spo2")}
    gap_time = {m: 0.0 for m in gap_hist}
    span_time = {m: 0.0 for m in gap_hist}
    shared = {"ecg_gaps": 0, "also_in_acc": 0, "also_in_resp": 0}
    var = {}
    agree = {}
    print("== A. gaps per session (ECG time vector, 2 ms nominal)")
    print("  date      gaps  total_gap  largest   by size " + " ".join(b[2] for b in BINS))
    for d in dates:
        p = h5_path(d)
        if not os.path.exists(p):
            print("  %s: no staged file" % d)
            continue
        with h5py.File(p, "r") as f:
            T = {"ecg": (find(f, "ELECTROCARDIOGRAM_8_CH", "t"), 2),
                 "resp": (find(f, "RESPIRATION_3_CH", "t"), 20),
                 "acc": (find(f, "ACCELEROMETER_3D", "t"), 10),
                 "temp": (find(f, "TEMPERATURE", "t"), 1000)}
            if "SPO2" in f:
                T["spo2"] = (find(f, "SPO2", "t"), 1000)
            l2 = find(f, "ELECTROCARDIOGRAM_8_CH", "l2/vEng")
            l1 = find(f, "ELECTROCARDIOGRAM_8_CH", "l1/vEng")
        G = {}
        for m, (t, nom) in T.items():
            idx, extra = gaps(t, nom)
            G[m] = (t[idx], t[idx + 1], extra)
            gap_time[m] += float(extra.sum())
            span_time[m] += (int(t[-1]) - int(t[0])) / 1000.0
            for lo, hi, name in BINS:
                gap_hist[m][name] += int(((extra >= lo) & (extra < hi)).sum())
        s0, s1, ex = G["ecg"]
        hist = [int(((ex >= lo) & (ex < hi)).sum()) for lo, hi, _ in BINS]
        print("  %s  %5d  %8.1f s  %7.1f s   %s" % (d, ex.size, ex.sum(), ex.max() if ex.size else 0.0,
                                                   " ".join("%6d" % h for h in hist)))
        # is an ECG gap of >= 1 s also a gap in acc / resp (overlapping in time)?
        for a0, a1, e in zip(s0, s1, ex):
            if e < 1.0:
                continue
            shared["ecg_gaps"] += 1
            for m, key in (("acc", "also_in_acc"), ("resp", "also_in_resp")):
                g0, g1, _ = G[m]
                if np.any((g0 < a1) & (g1 > a0)):
                    shared[key] += 1
        out["gaps"][d] = {"ecg_gaps": int(ex.size), "ecg_gap_s": float(ex.sum()),
                          "ecg_largest_s": float(ex.max()) if ex.size else 0.0}
        t0 = int(min(t[0] for t, _ in T.values())); t1 = int(max(t[-1] for t, _ in T.values()))
        u0 = dt.datetime.fromtimestamp(t0 / 1000, dt.timezone.utc); u1 = dt.datetime.fromtimestamp(t1 / 1000, dt.timezone.utc)
        out["dates"][d] = {"utc_start": u0.isoformat(), "utc_end": u1.isoformat(), "t0": t0, "t1": t1}

        # ---- B. HR variants against the authors' column
        pv = os.path.join(RES, "mat_cte", d + "_Variable.mat")
        if os.path.exists(pv):
            V = mat_table.read_table(pv)
            hv = hr_variants(l2, l1)
            n_rows, n_min = len(V["hr"]), l2.size // 30000
            rec = {"rows": n_rows, "minutes": n_min, "authors_lag1": lag1(V["hr"]),
                   "authors_rr_lag1": lag1(V["rr"]), "authors_unique_hr": int(np.unique(V["hr"]).size),
                   "authors_integer": bool(np.all(V["hr"] == np.round(V["hr"])))}
            m = min(n_rows, n_min)
            for name, x in hv.items():
                a, bb = x[:m], V["hr"][:m]
                rec[name] = {"mean": float(x.mean()), "lag1": lag1(x),
                             "mean_abs_diff": float(np.abs(a - bb).mean()),
                             "within2": float((np.abs(a - bb) <= 2).mean()),
                             "corr": float(np.corrcoef(a, bb)[0, 1]) if a.std() > 0 and bb.std() > 0 else np.nan}
                agree.setdefault(name, []).append((a, bb))
            # best lag between the port and the authors' series (+-10 min)
            best = (0, -2.0)
            a = hv["adapt_p99.5x0.4"]
            for lag in range(-10, 11):
                x = a[max(0, lag):m + min(0, lag)]; y = V["hr"][max(0, -lag):m - max(0, lag)]
                k = min(len(x), len(y))
                if k > 10 and x[:k].std() > 0 and y[:k].std() > 0:
                    c = float(np.corrcoef(x[:k], y[:k])[0, 1])
                    if c > best[1]:
                        best = (lag, c)
            rec["best_lag"], rec["best_lag_corr"] = best
            var[d] = rec
            out["hr"][d] = rec

    print("\n  gap counts by size, all sessions:")
    for m in gap_hist:
        print("    %-5s %s | uncovered %.1f s of %.1f h span (%.2f%%)" % (
            m, "  ".join("%s: %d" % kv for kv in gap_hist[m].items()), gap_time[m], span_time[m] / 3600,
            100 * gap_time[m] / span_time[m] if span_time[m] else 0))
    print("  ECG gaps of 1 s or more: %d; overlapping an accelerometer gap: %d; overlapping a respiration gap: %d" % (
        shared["ecg_gaps"], shared["also_in_acc"], shared["also_in_resp"]))
    out["gap_hist"] = gap_hist; out["gap_time_s"] = gap_time; out["span_time_s"] = span_time; out["shared"] = shared

    print("\n== B. authors' per-minute HR (Variable.mat) vs HR recomputed from lead II")
    print("  date      rows  minutes  authors: lag1  rr_lag1  | port: mean  lag1  corr  | adaptive: mean  lag1  corr  MAD  best_lag(corr)")
    for d, r in var.items():
        print("  %s  %4d  %7d  %13.2f  %7.2f  | %10.1f  %4.2f  %5.2f | %14.1f  %4.2f  %5.2f  %5.1f  %+d (%.2f)" % (
            d, r["rows"], r["minutes"], r["authors_lag1"], r["authors_rr_lag1"],
            r["port"]["mean"], r["port"]["lag1"], r["port"]["corr"],
            r["adapt_p99.5x0.4"]["mean"], r["adapt_p99.5x0.4"]["lag1"], r["adapt_p99.5x0.4"]["corr"],
            r["adapt_p99.5x0.4"]["mean_abs_diff"], r["best_lag"], r["best_lag_corr"]))
    print("  pooled over all minutes:")
    out["hr_pooled"] = {}
    for name, pairs in agree.items():
        a = np.concatenate([p[0] for p in pairs]); b = np.concatenate([p[1] for p in pairs])
        res = {"mean": float(a.mean()), "mean_abs_diff": float(np.abs(a - b).mean()),
               "within2": float((np.abs(a - b) <= 2).mean()), "within10": float((np.abs(a - b) <= 10).mean()),
               "corr": float(np.corrcoef(a, b)[0, 1])}
        out["hr_pooled"][name] = res
        print("    %-18s mean %.1f  mean|diff| %.1f  within 2 bpm %.1f%%  within 10 bpm %.1f%%  corr %.3f" % (
            name, res["mean"], res["mean_abs_diff"], 100 * res["within2"], 100 * res["within10"], res["corr"]))
    al = np.array([r["authors_lag1"] for r in var.values()]); ml = np.array([r["adapt_p99.5x0.4"]["lag1"] for r in var.values()])
    rl = np.array([r["authors_rr_lag1"] for r in var.values()])
    print("  minute-to-minute lag-1 autocorrelation, median over sessions: authors' hr %.2f, authors' rr %.2f, recomputed hr %.2f" % (
        np.nanmedian(al), np.nanmedian(rl), np.nanmedian(ml)))
    out["lag1"] = {"authors_hr": float(np.nanmedian(al)), "authors_rr": float(np.nanmedian(rl)), "recomputed_hr": float(np.nanmedian(ml))}
    mism = {d: (r["rows"], r["minutes"]) for d, r in var.items() if r["rows"] != r["minutes"]}
    print("  sessions where Variable.mat rows differ from whole ECG minutes:", mism)
    out["row_mismatch"] = mism

    print("\n== C. dates")
    for d, r in out["dates"].items():
        u = r["utc_start"][:10].replace("-", "")
        if u != d:
            print("  file %s holds timestamps %s .. %s (UTC)" % (d, r["utc_start"], r["utc_end"]))
    ds = sorted(out["dates"].items(), key=lambda kv: kv[1]["t0"])
    for (d1, r1), (d2, r2) in zip(ds, ds[1:]):
        if r2["t0"] < r1["t1"]:
            print("  overlap in time: %s and %s" % (d1, d2))
    with open(os.path.join(RES, "investigate.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)
    print("\nwrote", os.path.join(RES, "investigate.json"))


if __name__ == "__main__":
    main()
