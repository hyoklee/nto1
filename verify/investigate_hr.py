#!/usr/bin/env python3
"""Is the per-minute heart rate in Variable.mat a heart rate?

investigate.py showed that the column is reproduced by counting every local
maximum of the band-passed lead II that is at least 150 samples from a higher
one, with no amplitude threshold. This script checks what that counter can
output at all (white noise, synthetic beats at known rates) and compares the
column with a rate taken from the periodicity of the ECG (autocorrelation).
"""
import glob
import json
import os

import h5py
import numpy as np
from scipy import signal

import mat_table

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "results")
CACHE = os.environ["CAE_DATAVERSE_CACHE"]
B, A = signal.butter(2, [4.0, 20.0], btype="bandpass", fs=500.0)


def count_nothresh(y):
    return signal.find_peaks(y, distance=150)[0].size


def ac_rate(y):
    """Beats per minute from the autocorrelation of the rectified band-passed
    signal, and the height of the autocorrelation peak (0..1)."""
    e = np.abs(y)
    e = np.convolve(e, np.ones(25) / 25.0, mode="same")[::5]      # 100 Hz envelope
    e = e - e.mean()
    n = e.size
    f = np.fft.rfft(e, 2 * n)
    ac = np.fft.irfft(f * np.conj(f))[:n]
    if ac[0] <= 0:
        return np.nan, 0.0
    ac = ac / ac[0]
    lo, hi = 30, 200                                              # 200 .. 30 bpm
    seg = ac[lo:hi + 1]
    pk = signal.find_peaks(seg)[0]
    if pk.size == 0:
        return np.nan, 0.0
    top = seg[pk].max()
    if not top > 0:
        return np.nan, 0.0
    first = pk[seg[pk] >= 0.9 * top][0]
    return 6000.0 / (lo + first), float(seg[first])


def synthetic():
    rng = np.random.default_rng(1)
    out = {"noise": [], "beats": {}}
    for _ in range(200):
        out["noise"].append(count_nothresh(signal.lfilter(B, A, rng.standard_normal(30000))))
    for bpm in (40, 50, 60, 70, 80, 90, 100, 110, 120, 140, 160, 180):
        c = []
        for _ in range(20):
            s = 0.05 * rng.standard_normal(30000)
            period = 30000.0 / bpm
            pos = (np.arange(bpm) * period + rng.uniform(0, period)).astype(int) % 30000
            for p in pos:                                          # a 20 ms, 1 mV spike per beat
                s[p:p + 10] += 1.0
            c.append(count_nothresh(signal.lfilter(B, A, s)))
        out["beats"][bpm] = (float(np.mean(c)), int(np.min(c)), int(np.max(c)))
    return out


def main():
    syn = synthetic()
    n = np.array(syn["noise"])
    print("== counter with no amplitude threshold (MinPeakDistance 150 samples at 500 Hz)")
    print("  on band-passed white noise, 200 one-minute windows: min %d, mean %.1f, max %d" % (n.min(), n.mean(), n.max()))
    print("  on synthetic beats (true rate -> counted, mean [min..max] of 20 windows):")
    for bpm, (m, lo, hi) in syn["beats"].items():
        print("    %3d bpm -> %6.1f [%d..%d]" % (bpm, m, lo, hi))

    dates = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(RES, "cte", "*.json")))
    rows = []
    allA, allN, allR, allQ, allAmp = [], [], [], [], []
    print("\n== per session: Variable.mat hr, the no-threshold count, and the autocorrelation rate")
    print("  date      minutes  authors(mean min max)   count(mean min max)   ac_rate(median)  periodic_min  amp_p99.5(median)")
    for d in dates:
        p = os.path.join(CACHE, "web_zenodo.org_records_23168228_files_%s.zip" % d, d + ".zip", d, d + ".h5")
        pv = os.path.join(RES, "mat_cte", d + "_Variable.mat")
        if not (os.path.exists(p) and os.path.exists(pv)):
            continue
        with h5py.File(p, "r") as f:
            g = f["ELECTROCARDIOGRAM_8_CH"]
            l2 = g[sorted(g.keys())[0]]["l2/vEng"][()].ravel()
        hr = np.asarray(mat_table.read_table(pv)["hr"], float)
        nw = l2.size // 30000
        cnt = np.zeros(nw); rate = np.full(nw, np.nan); q = np.zeros(nw); amp = np.zeros(nw)
        for i in range(nw):
            y = signal.lfilter(B, A, l2[i * 30000:(i + 1) * 30000].astype(np.float64))
            cnt[i] = count_nothresh(y)
            rate[i], q[i] = ac_rate(y)
            amp[i] = np.percentile(np.abs(y), 99.5)
        m = min(nw, hr.size)
        good = q[:m] >= 0.5
        print("  %s  %7d  %6.1f %4.0f %4.0f        %6.1f %4.0f %4.0f       %8.1f      %5.1f%%        %8.3f" % (
            d, nw, hr.mean(), hr.min(), hr.max(), cnt.mean(), cnt.min(), cnt.max(),
            np.nanmedian(rate[:m][good]) if good.any() else np.nan, 100.0 * good.mean(), np.median(amp)))
        rows.append({"date": d, "minutes": int(nw), "authors_mean": float(hr.mean()), "authors_min": float(hr.min()),
                     "authors_max": float(hr.max()), "count_mean": float(cnt.mean()), "count_min": float(cnt.min()),
                     "count_max": float(cnt.max()), "ac_median": float(np.nanmedian(rate[:m][good])) if good.any() else None,
                     "periodic_frac": float(good.mean()), "amp_median": float(np.median(amp))})
        allA.append(hr[:m]); allN.append(cnt[:m]); allR.append(rate[:m]); allQ.append(q[:m]); allAmp.append(amp[:m])
    a = np.concatenate(allA); c = np.concatenate(allN); r = np.concatenate(allR); q = np.concatenate(allQ); amp = np.concatenate(allAmp)
    out = {"synthetic": {"noise_min": int(n.min()), "noise_mean": float(n.mean()), "noise_max": int(n.max()),
                         "beats": {str(k): v for k, v in syn["beats"].items()}}, "sessions": rows}
    print("\n== pooled over %d minutes" % a.size)
    print("  Variable.mat hr: min %.0f, max %.0f; no-threshold count: min %.0f, max %.0f" % (a.min(), a.max(), c.min(), c.max()))
    print("  Variable.mat hr vs no-threshold count: mean |diff| %.2f, within 2 bpm %.1f%%, within 5 bpm %.1f%%, corr %.3f" % (
        np.abs(a - c).mean(), 100 * (np.abs(a - c) <= 2).mean(), 100 * (np.abs(a - c) <= 5).mean(), np.corrcoef(a, c)[0, 1]))
    out["pooled"] = {"n": int(a.size), "count_mad": float(np.abs(a - c).mean()), "count_within2": float((np.abs(a - c) <= 2).mean()),
                     "count_within5": float((np.abs(a - c) <= 5).mean()), "count_corr": float(np.corrcoef(a, c)[0, 1])}
    for thr in (0.5, 0.7):
        g = (q >= thr) & np.isfinite(r)
        if g.sum() < 10:
            continue
        lowm = g & (r < 95)
        highm = g & (r >= 100)
        print("  minutes with a clear rhythm (autocorrelation peak >= %.1f): %d (%.1f%%)" % (thr, g.sum(), 100.0 * g.mean()))
        print("    autocorrelation rate: median %.1f, 5th..95th pct %.1f..%.1f; below 95 bpm in %d minutes (%.1f%%)" % (
            np.median(r[g]), np.percentile(r[g], 5), np.percentile(r[g], 95), lowm.sum(), 100.0 * lowm.sum() / g.sum()))
        print("    Variable.mat hr vs autocorrelation rate: mean |diff| %.1f, within 5 bpm %.1f%%, corr %.3f" % (
            np.abs(a[g] - r[g]).mean(), 100 * (np.abs(a[g] - r[g]) <= 5).mean(), np.corrcoef(a[g], r[g])[0, 1]))
        if highm.sum() > 10:
            print("    where the rhythm is 100 bpm or faster (%d min): Variable.mat mean %.1f vs rate %.1f, within 5 bpm %.1f%%" % (
                highm.sum(), a[highm].mean(), r[highm].mean(), 100 * (np.abs(a[highm] - r[highm]) <= 5).mean()))
        if lowm.sum() > 10:
            print("    where the rhythm is under 95 bpm (%d min): Variable.mat mean %.1f (min %.0f) vs rate %.1f" % (
                lowm.sum(), a[lowm].mean(), a[lowm].min(), r[lowm].mean()))
        out["pooled"]["q%.1f" % thr] = {"n": int(g.sum()), "frac": float(g.mean()), "rate_median": float(np.median(r[g])),
                                        "low_n": int(lowm.sum()), "high_n": int(highm.sum()),
                                        "mad": float(np.abs(a[g] - r[g]).mean()), "corr": float(np.corrcoef(a[g], r[g])[0, 1]),
                                        "high_authors": float(a[highm].mean()) if highm.any() else None,
                                        "high_rate": float(r[highm].mean()) if highm.any() else None,
                                        "high_within5": float((np.abs(a[highm] - r[highm]) <= 5).mean()) if highm.any() else None,
                                        "low_authors": float(a[lowm].mean()) if lowm.any() else None,
                                        "low_rate": float(r[lowm].mean()) if lowm.any() else None}
    flat = amp < 0.37
    print("  minutes where the band-passed lead II stays under the hr.m threshold of 0.37 (99.5th pct of |y|): %d (%.1f%%); Variable.mat hr there: mean %.1f" % (
        flat.sum(), 100.0 * flat.mean(), a[flat].mean() if flat.any() else float("nan")))
    out["pooled"]["flat_n"] = int(flat.sum()); out["pooled"]["flat_authors_mean"] = float(a[flat].mean()) if flat.any() else None
    with open(os.path.join(RES, "investigate_hr.json"), "w") as f:
        json.dump(out, f, indent=1, default=float)


if __name__ == "__main__":
    main()
