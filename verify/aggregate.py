#!/usr/bin/env python3
"""Combine the per-session results into claim checks and a timing comparison.

Reads results/h5/*.json (plain files) and results/cte/*.json (read back from
CTE after CAE ingestion), checks that the two agree, and prints the numbers
behind each claim of the paper. Writes results/summary.json.
"""
import datetime as dt
import glob
import json
import math
import os
import sys

import numpy as np
from scipy import stats

import mat_table

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")

# Table 5 of the paper: date -> (start hh:mm:ss, duration hh:mm:ss, phase, Tskin error)
TABLE5 = {
    "20240113": ("10:00:00", "01:29:36", "Race", False), "20240109": ("06:00:00", "03:10:12", "Race", False),
    "20240108": ("07:00:00", "01:59:21", "Race", False), "20231231": ("07:00:00", "01:00:40", "Race", False),
    "20231230": ("06:00:00", "03:24:00", "Race", False), "20231229": ("08:45:00", "02:51:52", "Race", False),
    "20231211": ("01:20:00", "05:42:45", "Train", True), "20231127": ("01:27:00", "04:13:28", "Train", True),
    "20231119": ("06:50:00", "02:36:39", "Train", True), "20231118": ("06:55:00", "06:49:42", "Train", True),
    "20231105": ("06:40:00", "02:13:41", "Train", True), "20231018": ("08:00:00", "01:57:40", "Train", True),
    "20231016": ("02:30:00", "04:19:56", "Train", True), "20231015": ("07:40:00", "02:30:02", "Train", True),
    "20231013": ("15:30:00", "01:27:01", "Train", True), "20231011": ("02:45:00", "03:58:30", "Train", True),
    "20231009": ("02:40:00", "04:31:27", "Train", True), "20231008": ("07:30:00", "02:11:27", "Train", True),
    "20231006": ("13:40:00", "04:10:27", "Train", True), "20231005": ("07:30:00", "01:55:56", "Train", False),
    "20231004": ("03:00:00", "04:10:10", "Train", False), "20231001": ("07:20:00", "02:30:19", "Train", True),
    "20230929": ("14:00:00", "03:22:21", "Train", True), "20230928": ("07:30:00", "01:55:18", "Train", True),
    "20230924": ("06:30:00", "02:27:25", "Train", True), "20230912": ("03:40:00", "03:21:15", "Train", True),
    "20230910": ("07:45:00", "02:10:46", "Train", True), "20230909": ("14:50:00", "03:02:05", "Train", False),
    "20230908": ("14:40:00", "03:54:35", "Train", False), "20230904": ("03:35:00", "03:21:03", "Train", False),
    "20230902": ("06:50:00", "00:55:13", "Train", False), "20230901": ("11:30:00", "09:16:02", "Train", True),
    "20230830": ("03:47:00", "03:23:56", "Train", False), "20230811": ("14:00:00", "03:40:19", "Train", False),
    "20230727": ("16:47:00", "02:48:16", "Train", False), "20230725": ("21:05:00", "08:11:37", "Train", False),
    "20230724": ("11:05:00", "06:44:06", "Train", False), "20230723": ("18:00:00", "03:23:01", "Train", False),
    "20230721": ("10:00:00", "03:20:17", "Train", False), "20230717": ("21:46:00", "09:13:11", "Train", False),
    "20230715": ("10:00:00", "02:51:04", "Train", False), "20230714": ("15:30:00", "02:59:45", "Train", False),
}
# Table 3: channel -> (mean, std)
TABLE3 = {
    "acc/x": (0.20, 1.47), "acc/y": (8.52, 1.82), "acc/z": (-2.35, 2.93),
    "lo/la": (4.34, 0.81), "lo/ll": (4.19, 0.77), "lo/ra": (4.04, 1.2),
    "ecg/l1": (0.17, 9.15), "ecg/l2": (4.17, 1.15),
    "resp/abd": (2.38, 0.10), "resp/trx": (1.65, 0.082), "resp/xif": (1.61, 0.082),
    "spo2/spo2_eng": (95.20, 2.49), "spo2/spo2_perfusion_eng": (94.49, 25.06),
    "spo2/spo2_quality_eng": (36.19, 37.92), "spo2/spo2_status_eng": (10.99, 9.55),
    "temp/t1": (36.88, 0.67), "temp/t2": (30.52, 5.41),
}


def hms(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + int(sec)


def fmt_hms(sec):
    sec = int(round(sec))
    return "%02d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)


def load(mode):
    out = {}
    for p in sorted(glob.glob(os.path.join(RES, mode, "*.json"))):
        with open(p) as f:
            out[os.path.basename(p)[:-5]] = json.load(f)
    return out


def pooled(sessions, key, sub=None):
    n = s = ss = 0.0
    lo, hi = math.inf, -math.inf
    for r in sessions.values():
        v = r["metrics"]["values"].get(key) if sub is None else sub(r)
        if not v or not v.get("n"):
            continue
        n += v["n"]; s += v["sum"]; ss += v["sumsq"]
        lo = min(lo, v["min"]); hi = max(hi, v["max"])
    if n == 0:
        return None
    mean = s / n
    return {"n": int(n), "mean": mean, "std": math.sqrt(max(ss / n - mean * mean, 0.0)),
            "min": lo, "max": hi}


def desc(x):
    x = np.asarray(x, dtype=np.float64)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return None
    return {"n": int(x.size), "min": float(x.min()), "mean": float(x.mean()),
            "max": float(x.max()), "std": float(x.std(ddof=1)) if x.size > 1 else 0.0,
            "p1": float(np.percentile(x, 1)), "p50": float(np.percentile(x, 50)),
            "p99": float(np.percentile(x, 99))}


def show(title, d, keys=("n", "min", "mean", "max", "std")):
    if d is None:
        print("  %-34s (no data)" % title)
        return
    print("  %-34s " % title + "  ".join(
        "%s=%s" % (k, ("%d" % d[k]) if k == "n" else ("%.3f" % d[k])) for k in keys if k in d))


def main():
    H, C = load("h5"), load("cte")
    S = {}
    print("sessions: h5=%d cte=%d" % (len(H), len(C)))

    # ---------------------------------------------------- integrity h5 vs cte
    both = sorted(set(H) & set(C))
    same_dig = [d for d in both if H[d]["digests"] == C[d]["digests"]]
    same_met = [d for d in both if H[d]["metrics"] == C[d]["metrics"]]
    same_mat = [d for d in both if H[d]["info"]["mat_sha256"] == C[d]["info"]["mat_sha256"]]
    n_arrays = sum(len(H[d]["digests"]) for d in both)
    print("\n== CAE ingestion integrity (plain h5py vs read back from CTE)")
    print("  sessions in both: %d; arrays compared: %d" % (len(both), n_arrays))
    print("  identical array digests: %d/%d sessions" % (len(same_dig), len(both)))
    print("  identical metrics:       %d/%d sessions" % (len(same_met), len(both)))
    print("  identical .mat members:  %d/%d sessions" % (len(same_mat), len(both)))
    S["integrity"] = {"sessions": len(both), "arrays": n_arrays, "digests_equal": len(same_dig),
                      "metrics_equal": len(same_met), "mat_equal": len(same_mat),
                      "loaded_bytes": sum(C[d]["info"]["loaded_bytes"] for d in both)}
    R = C if C else H   # claims are checked on what came back from CTE
    dates = sorted(R)

    # --------------------------------------------------------- repository
    print("\n== Repository and file structure")
    train = [d for d in dates if TABLE5.get(d, ("", "", "?", 0))[2] == "Train"]
    race = [d for d in dates if TABLE5.get(d, ("", "", "?", 0))[2] == "Race"]
    print("  sessions verified: %d (train %d: %s..%s; race %d: %s..%s)" % (
        len(dates), len(train), train[0] if train else "-", train[-1] if train else "-",
        len(race), race[0] if race else "-", race[-1] if race else "-"))
    disc = sorted({int(C[d]["timing"].get("datasets_discovered", -1)) for d in C})
    filt = sorted({int(C[d]["timing"].get("datasets_filtered", -1)) for d in C})
    nfile = sorted({H[d]["info"]["datasets_in_file"] for d in H})
    members = sorted({tuple(sorted(os.path.basename(m) if not m.endswith(".h5") else "<date>.h5"
                                   for m in H[d]["info"].get("zip_members", []) if not m.endswith("/")))
                      for d in H})
    print("  datasets per .h5 (h5py):", nfile, "| CAE discovered:", disc, "selected:", filt)
    print("  zip members:", members)
    print("  CTE tags per session:", sorted({C[d]["info"]["cte_tags"] for d in C}))
    print("  root attributes:", sorted({tuple(sorted(H[d]["info"]["root_attrs"])) for d in H}))
    print("  dtypes:", sorted({(k.split("/")[-1] if k.endswith("/t") else "value", v)
                               for d in R for k, v in R[d]["info"]["dtypes"].items()}))
    print("  temperature devices:", sorted({tuple(R[d]["metrics"]["temp_devices"]) for d in R}))
    S["structure"] = {"sessions": len(dates), "train": len(train), "race": len(race),
                      "datasets_in_file": nfile, "cae_discovered": disc, "cae_selected": filt}

    # ------------------------------------------------- durations and starts
    print("\n== Durations and start times (Table 5)")
    print("  date      phase  paper_dur  measured   diff_s  paper_start  meas(+3h)  meas(UTC)")
    durs, dur_diff, start_diff3 = [], [], []
    for d in dates:
        tm = R[d]["metrics"]["time"]
        t0 = min(v["t0_ms"] for v in tm.values()) / 1000.0
        t1 = max(v["t1_ms"] for v in tm.values()) / 1000.0
        dur = t1 - t0
        durs.append(dur)
        p_start, p_dur, phase, _ = TABLE5[d]
        utc = dt.datetime.fromtimestamp(t0, dt.timezone.utc)
        loc = utc + dt.timedelta(hours=3)
        dd = dur - hms(p_dur)
        dur_diff.append(dd)
        sd = (loc.hour * 3600 + loc.minute * 60 + loc.second) - hms(p_start)
        start_diff3.append(sd)
        print("  %s  %-5s  %s   %s  %+7.0f  %s     %s   %s%s" % (
            d, phase, p_dur, fmt_hms(dur), dd, p_start, loc.strftime("%H:%M:%S"),
            utc.strftime("%Y-%m-%d %H:%M:%S"), "" if loc.strftime("%Y%m%d") == d else "  (local date %s)" % loc.strftime("%Y%m%d")))
    durs = np.array(durs); dur_diff = np.array(dur_diff); start_diff3 = np.array(start_diff3)
    print("  duration: min %s max %s total %.1f h; sessions under 1 h: %d; over 9 h: %d" % (
        fmt_hms(durs.min()), fmt_hms(durs.max()), durs.sum() / 3600, int((durs < 3600).sum()), int((durs > 9 * 3600).sum())))
    print("  |measured - Table 5 duration|: median %.0f s, max %.0f s; within 5 s: %d/%d; within 60 s: %d/%d" % (
        np.median(np.abs(dur_diff)), np.abs(dur_diff).max(), int((np.abs(dur_diff) <= 5).sum()), len(dates),
        int((np.abs(dur_diff) <= 60).sum()), len(dates)))
    print("  start (t0+3h) vs Table 5: within 5 min: %d/%d; within 1 h: %d/%d; median |diff| %.0f min" % (
        int((np.abs(start_diff3) <= 300).sum()), len(dates), int((np.abs(start_diff3) <= 3600).sum()), len(dates),
        np.median(np.abs(start_diff3)) / 60))
    S["durations"] = {"min_s": float(durs.min()), "max_s": float(durs.max()), "total_h": float(durs.sum() / 3600),
                      "under_1h": int((durs < 3600).sum()), "over_9h": int((durs > 9 * 3600).sum()),
                      "dur_within_5s": int((np.abs(dur_diff) <= 5).sum()), "dur_within_60s": int((np.abs(dur_diff) <= 60).sum()),
                      "dur_max_abs_diff_s": float(np.abs(dur_diff).max()),
                      "start_within_5min": int((np.abs(start_diff3) <= 300).sum()),
                      "start_within_1h": int((np.abs(start_diff3) <= 3600).sum())}

    # ------------------------------------------- sampling rate, completeness
    print("\n== Sampling rate and completeness, per modality over all sessions")
    print("  modality  nominal  dt_median(ms)        fs_est range          sessions_with_gaps  gaps  missing_samples  missing_%  nonmono")
    S["sampling"] = {}
    for mod, fs in (("ecg", 500), ("resp", 50), ("acc", 100), ("lo", 1), ("temp1", 1), ("temp2", 1), ("spo2", 1)):
        rows = [R[d]["metrics"]["time"][mod] for d in dates if mod in R[d]["metrics"]["time"]]
        if not rows:
            continue
        med = sorted({r["dt_median_ms"] for r in rows})
        fse = [r["fs_est_hz"] for r in rows]
        gaps = sum(r["n_gaps"] for r in rows)
        sg = sum(1 for r in rows if r["n_gaps"] > 0)
        miss = sum(r["missing_vs_nominal"] for r in rows)
        exp = sum(r["expected_n_at_nominal"] for r in rows)
        nm = sum(r["n_nonmonotonic"] for r in rows)
        print("  %-8s  %4d Hz  %-18s  %9.4f..%-9.4f  %3d/%-3d             %6d  %12d  %8.3f  %d" % (
            mod, fs, med, min(fse), max(fse), sg, len(rows), gaps, miss, 100.0 * miss / exp, nm))
        S["sampling"][mod] = {"nominal_hz": fs, "dt_median_ms": med, "fs_est_min": min(fse), "fs_est_max": max(fse),
                              "sessions_with_gaps": sg, "sessions": len(rows), "gaps": gaps,
                              "missing_samples": miss, "expected_samples": exp, "missing_pct": 100.0 * miss / exp,
                              "gap_extra_s": sum(r["gap_extra_s"] for r in rows), "nonmonotonic": nm}
    ss = np.array([R[d]["metrics"]["sync"]["start_spread_s"] for d in dates])
    es = np.array([R[d]["metrics"]["sync"]["end_spread_s"] for d in dates])
    print("  start spread across modalities: median %.1f s, max %.1f s; end spread: median %.1f s, max %.1f s" % (
        np.median(ss), ss.max(), np.median(es), es.max()))
    # which modality starts late
    late = {}
    for d in dates:
        tm = R[d]["metrics"]["time"]
        first = min(v["t0_ms"] for v in tm.values())
        for m, v in tm.items():
            late.setdefault(m, []).append((v["t0_ms"] - first) / 1000.0)
    print("  start offset from the earliest modality, median / max (s):",
          {m: (round(float(np.median(v)), 2), round(float(np.max(v)), 1)) for m, v in late.items()})
    S["sync"] = {"start_spread_median_s": float(np.median(ss)), "start_spread_max_s": float(ss.max()),
                 "end_spread_median_s": float(np.median(es)), "end_spread_max_s": float(es.max()),
                 "start_offset_median_s": {m: float(np.median(v)) for m, v in late.items()},
                 "start_offset_max_s": {m: float(np.max(v)) for m, v in late.items()}}

    # ------------------------------------------------------------ Table 3
    print("\n== Table 3: mean +/- std of the device-processed signals, pooled over all samples")
    print("  channel                     paper              measured (raw)            n")
    S["table3"] = {}
    for key, (pm, ps) in TABLE3.items():
        p = pooled(R, key)
        if p is None:
            continue
        print("  %-26s %8.2f +/- %-6.2f  %10.3f +/- %-9.3f  %d  [min %.2f max %.2f]" % (
            key, pm, ps, p["mean"], p["std"], p["n"], p["min"], p["max"]))
        S["table3"][key] = {"paper_mean": pm, "paper_std": ps, **p}
    t1in = pooled(R, None, sub=lambda r: r["metrics"].get("temperature", {}).get("t1_in_range_stats"))
    if t1in:
        print("  temp/t1 within 34-42 C     %8.2f +/- %-6.2f  %10.3f +/- %-9.3f  %d" % (36.88, 0.67, t1in["mean"], t1in["std"], t1in["n"]))
        S["table3"]["temp/t1_in_34_42"] = t1in
    # lead-off channels: how many sessions are all zero
    zero_lo = [d for d in dates if all(R[d]["metrics"]["values"]["lo/" + c]["max"] == 0.0 and
                                       R[d]["metrics"]["values"]["lo/" + c]["min"] == 0.0 for c in ("la", "ll", "ra"))]
    print("  lead-off la/ll/ra identically zero in %d/%d sessions" % (len(zero_lo), len(dates)))
    S["leadoff_all_zero_sessions"] = len(zero_lo)

    # --------------------------------------------------------- temperature
    print("\n== Temperature: t1 plausibility per session vs the 'Tskin error' note of Table 5")
    print("  date      note   t1 mean  t1 in 34-42   t2 mean  max|t1-t2|")
    tp = fp = fn = tn = 0
    maxdiff_all, maxdiff_ok = [], []
    rows = []
    for d in dates:
        T = R[d]["metrics"].get("temperature")
        if not T:
            continue
        err = TABLE5[d][3]
        v1 = R[d]["metrics"]["values"]["temp/t1"]; v2 = R[d]["metrics"]["values"]["temp/t2"]
        frac = T["t1_frac_in_34_42"]
        rows.append((d, err, v1["mean"], frac, v2["mean"], T["max_abs_t1_minus_t2"]))
        maxdiff_all.append(T["max_abs_t1_minus_t2"])
        if not err:
            maxdiff_ok.append(T["max_abs_t1_minus_t2"])
        print("  %s  %-5s  %7.2f  %10.1f%%  %7.2f  %8.2f" % (d, "error" if err else "-", v1["mean"], 100 * frac, v2["mean"], T["max_abs_t1_minus_t2"]))
    fr_err = [r[3] for r in rows if r[1]]; fr_ok = [r[3] for r in rows if not r[1]]
    print("  t1 fraction inside 34-42 C: 'error' sessions mean %.1f%% (n=%d), other sessions mean %.1f%% (n=%d)" % (
        100 * np.mean(fr_err) if fr_err else float("nan"), len(fr_err), 100 * np.mean(fr_ok) if fr_ok else float("nan"), len(fr_ok)))
    print("  max |t1-t2| over all sessions: %.2f C (paper: 3.46); over sessions without the error note: %.2f C" % (
        max(maxdiff_all), max(maxdiff_ok) if maxdiff_ok else float("nan")))
    S["temperature"] = {"rows": rows, "max_abs_diff_all": max(maxdiff_all),
                        "max_abs_diff_no_error": max(maxdiff_ok) if maxdiff_ok else None,
                        "mean_frac_in_range_error": float(np.mean(fr_err)) if fr_err else None,
                        "mean_frac_in_range_ok": float(np.mean(fr_ok)) if fr_ok else None}

    # ------------------------------------------- authors' processed variables
    print("\n== Authors' processed variables (Variable.mat, PRQ.mat; ingested as blobs)")
    V, P = {}, {}
    matdir = os.path.join(RES, "mat_cte" if C else "mat_h5")
    for d in dates:
        pv = os.path.join(matdir, d + "_Variable.mat"); pp = os.path.join(matdir, d + "_PRQ.mat")
        if os.path.exists(pv):
            try:
                V[d] = mat_table.read_table(pv)
            except Exception as e:
                print("  cannot read", pv, e)
        if os.path.exists(pp):
            P[d] = mat_table.read_prq(pp)
    print("  Variable.mat read: %d sessions; columns: %s" % (len(V), sorted({tuple(v) for v in V.values()})))
    rows_tot = sum(len(v["hr"]) for v in V.values() if "hr" in v)
    mins_tot = sum(len(R[d]["metrics"]["hr_per_min"]) for d in V)
    print("  rows (minutes) in Variable.mat: %d; whole minutes of ECG in the .h5: %d" % (rows_tot, mins_tot))
    S["authors"] = {"sessions": len(V), "rows": rows_tot, "h5_minutes": mins_tot}
    cat = {}
    for col in ("hr", "rr", "Spo2", "T1", "T2", "Az"):
        xs = [v[col] for v in V.values() if col in v]
        if xs:
            cat[col] = np.concatenate(xs)
    paper7 = {"hr": (99, 139, 180, 21), "rr": (23, 32, 40, 4.83), "Spo2": (90, 95, 100, 2.49),
              "T1": (35, 37, 39, 0.67), "T2": (None, 30.52, None, 5.41), "Az": (None, -2.35, None, 2.93)}
    print("  column  paper(min/avg/max, std)        Variable.mat pooled over minutes")
    for col, x in cat.items():
        dsc = desc(x)
        pmn, pav, pmx, psd = paper7[col]
        print("  %-5s   %s/%s/%s, %s   -> " % (col, pmn, pav, pmx, psd) +
              "min %.2f  mean %.2f  max %.2f  std %.2f  p1 %.2f  p99 %.2f  n %d" % (
                  dsc["min"], dsc["mean"], dsc["max"], dsc["std"], dsc["p1"], dsc["p99"], dsc["n"]))
        S["authors"][col] = dsc
    # session-level means of the authors' variables
    sm = {col: np.array([np.nanmean(V[d][col]) for d in sorted(V) if col in V[d]]) for col in cat}
    for col, x in sm.items():
        dsc = desc(x)
        print("  session means %-5s min %.2f mean %.2f max %.2f std %.2f (n=%d)" % (col, dsc["min"], dsc["mean"], dsc["max"], dsc["std"], dsc["n"]))
        S["authors"]["session_mean_" + col] = dsc
    # PRQ
    if P:
        prq = np.concatenate(list(P.values()))
        prq = prq[np.isfinite(prq)]
        hist, edges = np.histogram(prq, bins=np.arange(0, 12.5, 0.5))
        mode_bin = edges[int(hist.argmax())]
        in45 = float(((prq >= 4) & (prq < 5)).mean()); in210 = float(((prq >= 2) & (prq <= 10)).mean())
        # per-session peak
        peaks = []
        for d, x in P.items():
            x = x[np.isfinite(x)]
            if x.size:
                h, e = np.histogram(x, bins=np.arange(0, 12.5, 0.5))
                peaks.append(e[int(h.argmax())] + 0.25)
        peaks = np.array(peaks)
        print("  PRQ.mat: %d values, mean %.2f, median %.2f; pooled histogram peak in [%.1f, %.1f); %.1f%% in [4,5), %.1f%% in [2,10]" % (
            prq.size, prq.mean(), np.median(prq), mode_bin, mode_bin + 0.5, 100 * in45, 100 * in210))
        print("  per-session PRQ histogram peak: %d/%d sessions peak within [4,5]; range %.2f..%.2f" % (
            int(((peaks >= 4) & (peaks <= 5)).sum()), peaks.size, peaks.min(), peaks.max()))
        # PRQ.mat == hr/rr of Variable.mat ?
        ok = tot = 0
        for d in P:
            if d in V and "hr" in V[d] and len(V[d]["hr"]) == len(P[d]):
                tot += 1
                with np.errstate(divide="ignore", invalid="ignore"):
                    q = V[d]["hr"] / V[d]["rr"]
                if np.allclose(q, P[d], rtol=1e-9, atol=1e-9, equal_nan=True):
                    ok += 1
        print("  PRQ.mat equals hr/rr of Variable.mat in %d/%d sessions" % (ok, tot))
        S["prq"] = {"n": int(prq.size), "mean": float(prq.mean()), "median": float(np.median(prq)),
                    "mode_bin": float(mode_bin), "frac_4_5": in45, "frac_2_10": in210,
                    "sessions_peak_4_5": int(((peaks >= 4) & (peaks <= 5)).sum()), "sessions": int(peaks.size),
                    "equals_hr_over_rr": ok, "compared": tot}

    # ----------------------------------- independent HR / RR from the raw .h5
    print("\n== Heart rate and respiration rate recomputed from the device signals")
    hr_all = np.concatenate([np.array(R[d]["metrics"]["hr_per_min"]) for d in dates])
    hz_all = np.concatenate([np.array(R[d]["metrics"]["hr_zero_phase_per_min"]) for d in dates])
    rr_all = np.concatenate([np.array(R[d]["metrics"]["rr_per_min"]) for d in dates])
    show("HR, hr.m port (one-pass filter)", desc(hr_all), ("n", "min", "p1", "mean", "p99", "max", "std"))
    show("HR, zero-phase filter (paper text)", desc(hz_all), ("n", "min", "p1", "mean", "p99", "max", "std"))
    show("RR, independent estimate", desc(rr_all), ("n", "min", "p1", "mean", "p99", "max", "std"))
    S["recomputed"] = {"hr_port": desc(hr_all), "hr_zero_phase": desc(hz_all), "rr": desc(rr_all)}
    # agreement with the authors' hr where the minute counts match
    diffs, diffs_rr, matched = [], [], 0
    for d in dates:
        if d in V and "hr" in V[d]:
            a = np.array(R[d]["metrics"]["hr_per_min"], dtype=float); b = V[d]["hr"]
            if len(a) == len(b):
                matched += 1
                diffs.append(a - b)
                r = np.array(R[d]["metrics"]["rr_per_min"], dtype=float)
                if len(r) >= len(b):
                    diffs_rr.append(r[:len(b)] - V[d]["rr"])
    print("  sessions where Variable.mat has one row per whole ECG minute: %d/%d" % (matched, len(V)))
    if diffs:
        dd = np.concatenate(diffs)
        print("  my hr.m port minus Variable.mat hr, minute by minute: mean %.2f, median %.2f, mean |diff| %.2f, within 2 bpm %.1f%%, identical %.1f%%" % (
            dd.mean(), np.median(dd), np.abs(dd).mean(), 100 * (np.abs(dd) <= 2).mean(), 100 * (dd == 0).mean()))
        S["recomputed"]["hr_vs_authors"] = {"sessions": matched, "mean_diff": float(dd.mean()), "mean_abs_diff": float(np.abs(dd).mean()),
                                            "within_2bpm": float((np.abs(dd) <= 2).mean()), "identical": float((dd == 0).mean())}
    if diffs_rr:
        dr = np.concatenate(diffs_rr)
        print("  my RR minus Variable.mat rr: mean %.2f, mean |diff| %.2f, within 3 breaths %.1f%%" % (
            dr.mean(), np.abs(dr).mean(), 100 * (np.abs(dr) <= 3).mean()))
        S["recomputed"]["rr_vs_authors"] = {"mean_diff": float(dr.mean()), "mean_abs_diff": float(np.abs(dr).mean()),
                                            "within_3": float((np.abs(dr) <= 3).mean())}

    # ----------------------------------------------------------------- SpO2
    print("\n== SpO2")
    raw = {k: np.concatenate([np.array(R[d]["metrics"]["spo2_raw"][k]) for d in dates])
           for k in ("spo2_eng", "spo2_perfusion_eng", "spo2_quality_eng", "spo2_status_eng")}
    sp = raw["spo2_eng"]
    show("raw spo2_eng", desc(sp))
    in_rng = (sp >= 90) & (sp <= 100)
    show("spo2_eng within 90-100", desc(sp[in_rng]))
    print("  samples outside 90-100: %.1f%% of all; value counts below 90: %d, above 100: %d, zero: %d" % (
        100 * (~in_rng).mean(), int((sp < 90).sum()), int((sp > 100).sum()), int((sp == 0).sum())))
    per = []
    for d in dates:
        x = np.array(R[d]["metrics"]["spo2_raw"]["spo2_eng"])
        if x.size:
            per.append(100 * ((x < 90) | (x > 100)).mean())
    per = np.array(per)
    print("  per-session %% outside 90-100: mean %.1f +/- %.1f (paper's exclusion: 13.8 +/- 11.8 per session, 38.8%% total)" % (
        np.nanmean(per), np.nanstd(per, ddof=1)))
    sdates = [d for d in dates if "spo2" in R[d]["metrics"]["time"]]
    print("  sessions with an SPO2 group: %d/%d; without: %s" % (len(sdates), len(dates), [d for d in dates if d not in sdates]))
    tm = [R[d]["metrics"]["time"]["spo2"] for d in sdates]
    cov = np.array([t["n"] / max(1.0, (R[d]["metrics"]["time"]["ecg"]["span_s"])) for t, d in zip(tm, sdates)])
    print("  SpO2 samples per second of session: mean %.3f, min %.3f, max %.3f (1.0 would be a full 1 Hz record)" % (
        cov.mean(), cov.min(), cov.max()))
    print("  time not covered by SpO2 samples: %.1f%% of all session time; per session mean %.1f +/- %.1f%%" % (
        100 * (1 - sum(t["n"] for t in tm) / sum(R[d]["metrics"]["time"]["ecg"]["span_s"] for d in sdates)),
        100 * (1 - cov).mean(), 100 * (1 - cov).std(ddof=1)))
    S["spo2"] = {"raw": desc(sp), "in_90_100": desc(sp[in_rng]), "frac_outside": float((~in_rng).mean()),
                 "per_session_outside_mean": float(np.nanmean(per)), "per_session_outside_std": float(np.nanstd(per, ddof=1)),
                 "coverage_mean": float(cov.mean()), "coverage_min": float(cov.min()), "coverage_max": float(cov.max()),
                 "uncovered_total_frac": float(1 - sum(t["n"] for t in tm) / sum(R[d]["metrics"]["time"]["ecg"]["span_s"] for d in sdates)),
                 "uncovered_per_session_mean": float((1 - cov).mean()), "uncovered_per_session_std": float((1 - cov).std(ddof=1))}

    # ------------------------------------------------------ statistical tests
    print("\n== Statistical tests on session means")
    paper_sw = {"hr": (0.975, 0.235), "rr": (0.968, 0.116), "T2": (0.946, 0.106), "T1": (0.956, 0.103),
                "Spo2": (0.920, 0.0007), "Az": (0.923, 0.0009)}
    S["stats"] = {"shapiro": {}, "spearman": {}}
    ok_dates = [d for d in sorted(V) if not TABLE5[d][3]]
    for src_name, means in (("Variable.mat", {c: {d: float(np.nanmean(V[d][c])) for d in sorted(V) if c in V[d]} for c in cat}),):
        print("  source: %s" % src_name)
        for col, (pw, pp) in paper_sw.items():
            if col not in means:
                continue
            use = ok_dates if col in ("T1", "T2") else sorted(means[col])
            x = np.array([means[col][d] for d in use if np.isfinite(means[col][d])])
            if x.size >= 3:
                w, p = stats.shapiro(x)
                print("    Shapiro-Wilk %-5s n=%2d  W=%.3f p=%.4f   (paper W=%.3f p=%s)" % (col, x.size, w, p, pw, pp))
                S["stats"]["shapiro"][col] = {"n": int(x.size), "W": float(w), "p": float(p), "paper_W": pw, "paper_p": pp}
        if "hr" in means and "Spo2" in means:
            ds = sorted(set(means["hr"]) & set(means["Spo2"]))
            r, p = stats.spearmanr([means["hr"][d] for d in ds], [means["Spo2"][d] for d in ds])
            print("    Spearman HR-SpO2 n=%d rho=%.3f p=%.4f   (paper rho=0.391 p=0.011, n=42)" % (len(ds), r, p))
            S["stats"]["spearman"]["hr_spo2"] = {"n": len(ds), "rho": float(r), "p": float(p)}
        if "T1" in means and "Az" in means:
            r, p = stats.spearmanr([means["T1"][d] for d in ok_dates], [means["Az"][d] for d in ok_dates])
            print("    Spearman Tskin-Accz n=%d rho=%.3f p=%.4f   (paper rho=0.471 p=0.027, n=22)" % (len(ok_dates), r, p))
            S["stats"]["spearman"]["t1_az"] = {"n": len(ok_dates), "rho": float(r), "p": float(p)}

    # ---------------------------------------------------------------- timing
    print("\n== Timing: verification without clio-core (curl + unzip + h5py) vs with clio-core (CAE + CTE)")
    print("  date      zip_MB  | base: fetch  extract  load  compute  total | clio: ingest (stage, assim)  load  compute  total | clio/base")
    T = {"rows": []}
    for d in both:
        h, c = H[d]["timing"], C[d]["timing"]
        if "fetch_s" not in h or "ingest_s" not in c:
            continue
        b_tot = h["fetch_s"] + h["extract_s"] + h["load_s"] + h["compute_s"]
        c_tot = c["ingest_s"] + c["load_s"] + c["compute_s"]
        mb = h["fetch_bytes"] / 1e6
        row = {"date": d, "zip_mb": mb, "b_fetch": h["fetch_s"], "b_extract": h["extract_s"], "b_load": h["load_s"],
               "b_compute": h["compute_s"], "b_total": b_tot, "c_ingest": c["ingest_s"], "c_stage": c.get("stage_s", float("nan")),
               "c_assim": c.get("assimilate_ms", float("nan")) / 1000.0, "c_load": c["load_s"], "c_compute": c["compute_s"],
               "c_total": c_tot, "c_requests": c.get("http_requests"), "loaded_mb": C[d]["info"]["loaded_bytes"] / 1e6,
               "h5_mb": H[d]["info"].get("h5_bytes", 0) / 1e6}
        T["rows"].append(row)
        print("  %s  %6.0f  | %10.1f  %7.2f  %4.2f  %7.2f  %6.1f | %11.1f (%5.0f, %5.2f)  %4.2f  %7.2f  %6.1f | %5.2f" % (
            d, mb, row["b_fetch"], row["b_extract"], row["b_load"], row["b_compute"], b_tot,
            row["c_ingest"], row["c_stage"], row["c_assim"], row["c_load"], row["c_compute"], c_tot, c_tot / b_tot))
    if T["rows"]:
        A = {k: np.array([r[k] for r in T["rows"]], dtype=float) for k in T["rows"][0] if k not in ("date", "c_requests")}
        n = len(T["rows"])
        tot = {k: float(np.nansum(v)) for k, v in A.items()}
        print("  totals over %d sessions (%.1f GB of zips, %.1f GB of .h5, %.1f GB loaded for the checks):" % (
            n, tot["zip_mb"] / 1e3, tot["h5_mb"] / 1e3, tot["loaded_mb"] / 1e3))
        print("    without clio-core: fetch %.0f s + extract %.0f s + load %.1f s + compute %.1f s = %.0f s (%.1f min)" % (
            tot["b_fetch"], tot["b_extract"], tot["b_load"], tot["b_compute"], tot["b_total"], tot["b_total"] / 60))
        print("    with clio-core:    ingest %.0f s (staging %.0f s, assimilation %.1f s) + load %.1f s + compute %.1f s = %.0f s (%.1f min)" % (
            tot["c_ingest"], tot["c_stage"], tot["c_assim"], tot["c_load"], tot["c_compute"], tot["c_total"], tot["c_total"] / 60))
        print("    download rate: curl %.2f MB/s, CAE staging %.2f MB/s" % (tot["zip_mb"] / tot["b_fetch"], tot["zip_mb"] / tot["c_stage"]))
        post_b = A["b_extract"] + A["b_load"] + A["b_compute"]
        post_c = (A["c_ingest"] - A["c_stage"]) + A["c_load"] + A["c_compute"]
        print("    after the bytes arrive: without %.1f s (extract+load+compute), with %.1f s (ingest minus staging + load + compute)" % (
            post_b.sum(), np.nansum(post_c)))
        ratio = A["c_total"] / A["b_total"]
        faster = int((ratio < 1).sum())
        w = stats.wilcoxon(A["c_total"], A["b_total"]) if n >= 6 else None
        print("    per-session total ratio clio/base: median %.2f, mean %.2f, min %.2f, max %.2f; clio faster in %d/%d sessions%s" % (
            np.median(ratio), ratio.mean(), ratio.min(), ratio.max(), faster, n,
            "; Wilcoxon signed-rank p=%.4f" % w.pvalue if w else ""))
        fr = A["c_stage"] / A["b_fetch"]
        print("    per-session fetch ratio (CAE staging / curl): median %.2f, mean %.2f; CAE faster in %d/%d" % (
            np.nanmedian(fr), np.nanmean(fr), int((fr < 1).sum()), n))
        big = A["zip_mb"] >= np.median(A["zip_mb"])
        print("    by size: larger half of zips ratio median %.2f; smaller half %.2f" % (np.median(ratio[big]), np.median(ratio[~big])))
        T["totals"] = tot
        T["n"] = n
        T["ratio_median"] = float(np.median(ratio)); T["ratio_mean"] = float(ratio.mean())
        T["clio_faster"] = faster
        T["wilcoxon_p"] = float(w.pvalue) if w else None
        T["post_base_s"] = float(post_b.sum()); T["post_clio_s"] = float(np.nansum(post_c))
        T["fetch_ratio_median"] = float(np.nanmedian(fr))
        T["rate_curl_mbs"] = tot["zip_mb"] / tot["b_fetch"]; T["rate_cae_mbs"] = tot["zip_mb"] / tot["c_stage"]
    S["timing"] = T

    # re-analysis runs (no network), if present
    RH, RC = load("re_h5"), load("re_cte")
    rb = sorted(set(RH) & set(RC))
    if rb:
        lh = sum(RH[d]["timing"]["load_s"] for d in rb); lc = sum(RC[d]["timing"]["load_s"] for d in rb)
        ch = sum(RH[d]["timing"]["compute_s"] for d in rb); cc = sum(RC[d]["timing"]["compute_s"] for d in rb)
        same = sum(1 for d in rb if RH[d]["digests"] == RC[d]["digests"])
        print("\n== Re-running the checks on data already local (%d sessions, no download)" % len(rb))
        print("    h5py from the .h5 files: load %.1f s, compute %.1f s" % (lh, ch))
        print("    from CTE:                load %.1f s, compute %.1f s" % (lc, cc))
        print("    identical arrays in %d/%d sessions" % (same, len(rb)))
        S["reanalysis"] = {"n": len(rb), "h5_load_s": lh, "cte_load_s": lc, "h5_compute_s": ch, "cte_compute_s": cc,
                           "identical": same}

    # second ingestion of sessions whose zip is already in the CAE cache
    rp = os.path.join(RES, "reingest.tsv")
    if os.path.exists(rp):
        rows = [l.rstrip("\n").split("\t") for l in open(rp)][1:]
        rows = [r for r in rows if len(r) >= 5 and r[1]]
        if rows:
            rs = np.array([float(r[1]) for r in rows]); am = np.array([float(r[2] or "nan") for r in rows])
            rq = np.array([float(r[3] or "nan") for r in rows]); rb_ = np.array([float(r[4] or "nan") for r in rows])
            print("\n== Ingesting again with the zip already in the CAE cache (%d sessions)" % len(rows))
            print("    total %.1f s (median %.2f s per session, max %.2f s); assimilation %.1f s of that" % (
                rs.sum(), np.median(rs), rs.max(), np.nansum(am) / 1000))
            print("    network: %.0f HTTP requests and %.1f kB per session (median), %.2f MB in total" % (
                np.nanmedian(rq), np.nanmedian(rb_) / 1e3, np.nansum(rb_) / 1e6))
            S["reingest"] = {"n": len(rows), "total_s": float(rs.sum()), "median_s": float(np.median(rs)),
                             "max_s": float(rs.max()), "assim_s": float(np.nansum(am) / 1000),
                             "bytes_total": float(np.nansum(rb_)), "requests_median": float(np.nanmedian(rq))}

    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(S, f, indent=1, default=float)
    print("\nwrote", os.path.join(RES, "summary.json"))


if __name__ == "__main__":
    main()
