# Concept: heart rate by per-minute peak counting

**Definition.** The heart rate in `Variable.mat` is the number of peaks found in each 60 s window of the band-passed lead II (4 to 20 Hz), with a minimum distance of 150 samples (0.3 s at 500 Hz) between peaks. The published `hr.m` also requires a peak height of 0.37 ([source-authors-code.md](source-authors-code.md)).

**Where it appears**
- **Paper:** HR min / average / max of 99 / 139 / 180 bpm (Table 7) *(per descriptor)*; [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md).
- **Dataset:** column `hr` of `Variable.mat`, pooled 99 / 140.2 / 179; [source-zenodo-23168228.md](source-zenodo-23168228.md).
- **PRQ:** `hr` is the numerator of [concept-prq.md](concept-prq.md).

## Which counter made the published values

Pooled over 8,731 minutes ([`verify/investigate.py`](../verify/investigate.py), [`verify/investigate_hr.py`](../verify/investigate_hr.py)):

| Counter | Mean | Mean difference to `Variable.mat` | Within 5 bpm |
|---|---|---|---|
| `hr.m` as published (height 0.37) | 93.7 | 46.6 | not computed (10.5% within 2 bpm) |
| Same, without the height threshold | 140.0 | 4.1 | 84.4% |

So the published column matches a counter that keeps every local maximum at least 150 samples from a higher one.

## What that counter can output

A signal band-passed to 4 to 20 Hz has a local maximum roughly every 125 samples or less. A minimum distance of 150 samples then leaves between about 100 and 200 peaks per minute for any input with content in that band. Only stretches of constant signal count lower.

| Input, one-minute windows | Counted |
|---|---|
| White noise (200 windows) | 140 to 158, mean 146.7 |
| Synthetic beats at 40 bpm | 141 to 151 |
| 60 bpm | 138 to 150 |
| 80 bpm | 160 to 161 |
| 90 bpm | 179 to 180 |
| 100 bpm | 104 to 113 |
| 120 bpm | 120 to 121 |
| 140 bpm | 140 to 141 |
| 180 bpm | 180 to 181 |

The counter is correct from about 100 bpm upward. Below that it reports a number between 138 and 180.

## Evidence in the recordings

- **`20230901`:** lead II is flat for all 555 minutes (99.5th percentile of the filtered signal 0.000 mV). `Variable.mat` lists 113 to 153 bpm, mean 147.6. That is the white-noise value.
- **`20230717`:** median amplitude 0.062 mV, below the `hr.m` threshold; `Variable.mat` mean 144.2.
- **Low-amplitude minutes:** in 1,198 minutes (13.7%) the filtered signal stays under 0.37. `Variable.mat` averages 145.0 there.
- **The minimum of 99** is the floor of the method.

## Cross-check with an independent rate (lower confidence)

An autocorrelation of the rectified, band-passed signal gives a rate without counting peaks. It is my own estimate, and it is only usable where the rhythm is clear (autocorrelation peak of 0.5 or more: 2,683 minutes, 30.7%).

| Minutes with a clear rhythm | Count | `Variable.mat` mean | Autocorrelation rate |
|---|---|---|---|
| Rhythm of 100 bpm or faster | 1,143 | 125.5 | 122.6 (81.1% within 5 bpm) |
| Rhythm under 95 bpm | 1,427 | 154.0 (minimum 109) | 77.1 |

The two agree above 100 bpm and disagree below, as the synthetic test predicts. An autocorrelation can lock onto twice the beat period, so the low rates are less certain than the floor itself.

**Related:** [concept-prq.md](concept-prq.md), [verify_paper_claims.md](verify_paper_claims.md)
