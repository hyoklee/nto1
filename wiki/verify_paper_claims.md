# Verification: the paper's claims against the dataset

## Question

Do the quantitative claims of the data descriptor ([source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md)) hold for the files on Zenodo ([source-zenodo-23168228.md](source-zenodo-23168228.md))?

## Method

- **Data:** all 42 session zips, 15.4 GB. From each `.h5`, the time vectors and engineering-unit channels (24 of 49 datasets), plus `Variable.mat` and `PRQ.mat`.
- **Two paths, same checks:** once through `h5py`, once through clio-core CAE and CTE. Both give identical arrays and metrics in 42 of 42 sessions ([cae_web_zip_hdf5.md](cae_web_zip_hdf5.md), [verify_performance.md](verify_performance.md)).
- **Scripts:** [`verify/verify_session.py`](../verify/verify_session.py) per session, [`verify/aggregate.py`](../verify/aggregate.py) for the tables, [`verify/investigate.py`](../verify/investigate.py), [`verify/investigate_hr.py`](../verify/investigate_hr.py) and [`verify/dupcheck.py`](../verify/dupcheck.py) for the follow-ups.
- **Output:** [`verify/results/summary.json`](../verify/results/summary.json) and the printed tables in [`verify/results/logs/`](../verify/results/logs/).
- **Run:** 2026-12-03.

## Result in brief

The structural claims hold. The completeness, timing and heart-rate claims do not.

## Claims that hold

| Claim in the paper | Measured |
|---|---|
| 42 sessions, 36 training and 6 race | 42 zips; 36 dated 2023-07-14 to 2023-12-11, 6 dated 2023-12-29 to 2024-01-13 |
| Each session has a `.h5`, `Variable.mat`, `PRQ.mat` | True for 42 of 42 |
| Nominal rates: ECG 500 Hz, acceleration 100 Hz, respiration 50 Hz, temperature 1 Hz | Median sample interval is exactly 2, 10, 20 and 1000 ms in every session |
| Timestamps are monotonic | No backward step in any channel |
| HR min/avg/max 99/139/180 | `Variable.mat` pooled: 99 / 140.2 / 179 |
| RR min/avg/max 23/32/40 | `Variable.mat` pooled: 23 / 31.7 / 39 |
| PRQ = HR / RR | `PRQ.mat` equals `hr ./ rr` of `Variable.mat` in 42 of 42 sessions |
| PRQ within 2 to 10, about 4 to 5 | 100% within 2 to 10; 65.5% within 4 to 5; mean 4.44 ([concept-prq.md](concept-prq.md)) |
| 20 sessions have a failed temperature sensor | In those sessions 3.2% of `t1` lies in 34 to 42 °C, against 49.0% in the other 22 |
| Respiration, SpO2 and acceleration means (Table 3) | Means agree within 0.9 units; the raw standard deviations are up to 6.6 times larger than printed |

The HR and RR ranges match the published `Variable.mat`. Whether `hr` is a heart rate is a separate matter; see section 3.

## Claims that the data contradict

### 1. "No dropped samples" and "no missing-data segments"

The paper's own test (expected samples from the time span against samples present) fails. Detail: [concept-completeness.md](concept-completeness.md).

| Modality | Sessions with gaps | Gaps | Missing samples | Missing |
|---|---|---|---|---|
| ECG, 500 Hz | 35 of 42 | 1,750 | 5,089,239 | 1.90% |
| Respiration, 50 Hz | 38 of 42 | 1,656 | 508,950 | 1.90% |
| Acceleration, 100 Hz | 39 of 42 | 1,696 | 1,017,901 | 1.90% |
| Temperature and lead-off, 1 Hz | 25 of 42 | 258 | 10,173 | 1.90% |
| SpO2, 1 Hz | 41 of 41 | 890 | 146,491 | 30.07% |

- Most ECG gaps are short: 1,574 of 1,750 are under 1 s, typically 0.1 s.
- Five sessions hold the long ones: `20230912` (91 min missing), `20230929` (50 min, one gap of 34 min), `20231001` (13 min), `20230910` (13 min), `20230924` (47 s).
- All 176 ECG gaps of 1 s or more coincide with a gap in acceleration and respiration. The whole device stream stopped, which is what acquisition or transmission loss looks like.

### 2. SpO2 is "42/42 sessions" at 1 Hz

- Session `20230901` has no `SPO2` group at all (44 datasets instead of 49).
- In the other 41 sessions SpO2 delivers 0.655 samples per second on average, and 32.1% of session time has no SpO2 sample.
- SpO2 starts a median of 64 s after the other channels, and up to 943 s after.

### 3. Heart rate (`hr` in `Variable.mat`)

Detail: [concept-heart-rate-counter.md](concept-heart-rate-counter.md), [source-authors-code.md](source-authors-code.md).

- **The published `hr.m` does not reproduce the published values.** A port gives a mean of 93.7 bpm, and 10.5% of minutes land within 2 bpm of `Variable.mat`.
- **Dropping the amplitude threshold does reproduce them:** 84.4% of minutes within 5 bpm, mean difference 4.1 bpm, correlation 0.79. That counter keeps every local maximum that is at least 150 samples from a higher one.
- **That counter cannot report a rate under about 100.** On white noise it returns 140 to 158. On synthetic beats at 40 to 90 bpm it returns 138 to 180. It is correct only from about 100 bpm upward.
- **Session `20230901` shows the effect.** Lead II is flat for all 555 minutes (99.5th percentile amplitude 0.000 mV), yet `Variable.mat` lists 113 to 153 bpm, mean 147.6. That is the white-noise value.
- In the 1,198 minutes where lead II stays under the `hr.m` threshold, `Variable.mat` still averages 145 bpm.
- So the reported minimum of 99 bpm is the floor of the method, not a measurement.
- A cross-check with lower confidence: in the 31% of minutes with a clear rhythm, an autocorrelation estimate agrees with `Variable.mat` above 100 bpm (122.6 against 125.5). Below 95 bpm it does not (77 against 154), and that is 53% of those minutes.
- `hr.m` uses a one-pass `filter` and a fixed threshold of 0.37. The paper describes zero-phase filtering and an adaptive threshold.

### 4. Timing

Detail: [concept-time-base.md](concept-time-base.md).

- **Durations:** measured duration is shorter than Table 5 in all but one session. Median difference 70 s, maximum 326 s (`20231004`). Only 4 sessions agree within 5 s.
- **Start times:** the paper says timestamps are referenced to GMT+3. With +3 h no session starts within 5 minutes of Table 5. Table 5 matches about +2 h for July to October and about +1 h for November to January.
- **Session range:** one session lasts 55 min 10 s (`20230902`), and two last over 9 hours.
- **Synchronisation:** channel end times differ by a median of 15.8 s and by up to 90 minutes.

### 5. Files that are not what their name says

- `20240108.zip` holds timestamps of 2024-01-13, 06:04 to 08:03 UTC. No recording dated 8 January exists in the archive.
- `20240113/Variable.mat` and `20240113/PRQ.mat` are byte-identical copies of the `20240109` files. They hold 190 rows for an 87-minute recording.

### 6. Table 3 and the temperature claim

| Channel | Paper | Raw data |
|---|---|---|
| Lead-off la / ll / ra | 4.34 / 4.19 / 4.04 mV | 0.103 / 0.100 / 0.094. The channels hold 0/1 flags, and are all zero in 14 sessions |
| ECG lead II mean | 4.17 ± 1.15 mV | 0.039 ± 18.3 mV |
| ECG lead I | 0.17 ± 9.15 mV | 0.003 ± 11.0 mV |
| `t1` (skin) | 36.88 ± 0.67 °C | 72.9 ± 174.8 °C raw; 35.93 ± 1.14 °C inside 34 to 42 °C |
| `t2` (ambient) | 30.52 ± 5.41 °C | 60.5 ± 118.2 °C raw |
| Largest `t1` to `t2` difference | 3.46 °C | 644 °C overall; 98.8 °C in sessions without the error note; 2.2 to 8.7 °C typical |

Three sessions without the "Tskin error" note still have no `t1` sample in 34 to 42 °C (`20230724`, `20231229`, `20231230`).

### 7. Statistics on session means

Recomputed from the published `Variable.mat`. The authors may have used a cleaned table that is not in the archive.

| Test | Paper | Recomputed |
|---|---|---|
| Shapiro-Wilk HR | W 0.975, p 0.235 | W 0.926, p 0.0098 |
| Shapiro-Wilk RR | W 0.968, p 0.116 | W 0.957, p 0.114 |
| Shapiro-Wilk Tenv | W 0.946, p 0.106 | W 0.853, p 0.0038 |
| Shapiro-Wilk Tskin | W 0.956, p 0.103 | W 0.937, p 0.170 |
| Shapiro-Wilk SpO2 | W 0.920, p 0.0007 | W 0.948, p 0.058 |
| Shapiro-Wilk Accz | W 0.923, p 0.0009 | W 0.831, p < 0.0001 |
| Spearman HR and SpO2 | rho 0.391, p 0.011, n 42 | rho 0.301, p 0.056, n 41 |
| Spearman Tskin and Accz | rho 0.471, p 0.027, n 22 | rho 0.379, p 0.082, n 22 |

Both correlations lose significance at 0.05. The HR and SpO2 test cannot use 42 sessions, because one session has no SpO2.

### 8. SpO2 exclusions

9.2% of SpO2 samples fall outside 90 to 100%. Per session that is 11.9 ± 11.9%, close to the paper's 13.8 ± 11.8%. The paper's "total: 38.8%" was not reproduced by range alone.

## Not checked

- The device-level and clinical validation, and the comparison of R-peak detectors (98.56% match).
- Figures, the WeatherSpark temperature correction, and the six chest leads `v1` to `v6` (excluded by the OMNI filter).
- Respiration rate. An independent estimate differs from `Variable.mat` by 8.7 breaths per minute on average, but which is right was not established.
- `README.txt`, `metadata.pdf` and the two example scripts of the Zenodo record.

## Confidence

- **Certain (direct counts on the files):** file structure, missing samples and gaps, the absent SpO2 group, the date of `20240108`, the duplicate `.mat` files, lead-off values, raw channel statistics.
- **Strong (reproduced numerically):** the no-threshold counter matches `Variable.mat`, and it cannot report under about 100.
- **Dependent on an assumption:** the statistics (they use the published `Variable.mat`), and the Table 5 offsets (the cause is unknown).
- **Lower:** the autocorrelation heart rate, and the respiration-rate estimate.

## Related

- [verify_performance.md](verify_performance.md), [overview.md](overview.md)
