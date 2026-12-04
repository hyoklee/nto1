# Source: the authors' MATLAB scripts (`function.zip`)

- **Provenance:** `function.zip` (3,264 bytes) in Zenodo record [10.5281/zenodo.23168228](https://doi.org/10.5281/zenodo.23168228), v4.0. See [source-zenodo-23168228.md](source-zenodo-23168228.md).
- **License:** CC BY 4.0 (the record's license).
- **Files:** [`raw/function/hr.m`](../raw/function/hr.m) (1,240 bytes), [`raw/function/PRQ.m`](../raw/function/PRQ.m) (644 bytes), [`raw/function/visualize.m`](../raw/function/visualize.m) (6,783 bytes).

The scripts were read, not run: no MATLAB here. [`verify/verify_session.py`](../verify/verify_session.py) ports `hr.m` to Python (`hr_per_minute`).

## `hr.m`

`[t, hr_bpm, hr_filtered] = hr(datetime_t, ECGl2)`

1. Split lead II into consecutive windows of 30,000 samples (60 s at 500 Hz).
2. Filter each window with `butter(2, [4 20]/(fs/2), 'bandpass')` and `filter` (one pass).
3. `findpeaks(ecg_filtered, 'MinPeakHeight', 0.37, 'MinPeakDistance', 150)`.
4. The number of peaks in the window is the heart rate in beats per minute.

## Where the code differs from the paper

| Topic | Paper *(per descriptor)* | Code |
|---|---|---|
| Filter | forward-backward, zero phase | `filter`, one pass |
| Threshold | adaptive, varies across segments | fixed `MinPeakHeight` of 0.37 |
| Time offset | timestamps referenced to GMT+3 | `visualize.m` sets `shift_h=2`; its comment says "+3 hours" |
| SpO2 rate | 1 Hz | `visualize.m` sets `fc=0.67` for SpO2 |
| Time unit | `.t` in seconds | `datetime(1970,1,1,shift_h,0,0,t)`: the seventh argument is milliseconds |

Other observations from reading the code:

- `hr.m` plots against a variable `tt` that the function never defines. As shipped it would stop in the first window.
- `visualize.m` calls the heart-rate function as `mio(...)`, not `hr(...)`.
- `visualize.m` hard-codes the device ids, for example `/ELECTROCARDIOGRAM_8_CH/0x026ffffe/`.
- `PRQ.m` computes `hr ./ rr` from `Variable.mat` for 42 folders, and writes the mean and then the standard deviation into the same cell `T(i,1)`.

## Does `hr.m` reproduce `Variable.mat`?

No. See [concept-heart-rate-counter.md](concept-heart-rate-counter.md).

| Variant of the port | Mean bpm | Within 2 bpm of `Variable.mat` | Correlation |
|---|---|---|---|
| As published (threshold 0.37, one pass) | 93.7 | 10.5% | −0.23 |
| Zero-phase filter, adaptive threshold | 80.3 | 9.8% | −0.21 |
| No amplitude threshold | 140.0 | 54.4% | 0.79 |

Pooled over 8,731 minutes of 42 sessions ([`verify/results/logs/investigate.out`](../verify/results/logs/investigate.out)).

## Related

- [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md)
- [concept-prq.md](concept-prq.md), [concept-time-base.md](concept-time-base.md)
