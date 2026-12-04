# Log

## [2026-12-01] ingest | Paper PDF (doi:10.1038/s41597-026-08691-1)

- Read the full "reference" PDF of the article in press. Saved as `raw/paper.pdf`.
- Page: [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md).

## [2026-12-01] test | OMNI files for the Zenodo zips, in clio-core

- Wrote `para_handcycling_omni.yaml` (all 42 sessions) and `para_handcycling_race_20231231_omni.yaml` (27 of 49 datasets) in clio-core, commit `43eff0930` on `dev`.
- Listing a session's members through CAE costs three requests and 65 kB.
- Copies are in `cae/handcycling/`.

## [2026-12-03] test | Pilot: one session through both paths (20231231)

- Found the facts the checks depend on: `t` is int64 milliseconds since the epoch, channels are float32, SpO2 is int32, 49 datasets, root attributes `_source`, `_uuid`, `_version`.
- `Variable.mat` holds a MATLAB `table`; `scipy.io.loadmat` returns it as opaque. `verify/mat_table.py` decodes it from the function workspace.
- Both paths gave identical arrays. Baseline fetch 33.1 s, CAE 54.1 s for this session.
- A runtime started from one `wsl.exe` call is gone when the call returns.

## [2026-12-03] test | Paired run, 42 sessions, with and without clio-core

- `verify/run_pair.sh file`, about 15:50 to 19:16 local time. 41 sessions passed on both paths.
- `20230901` failed on both paths with `KeyError: 'spo2/t'`: that file has no `SPO2` group. Added guards for a missing modality and re-ran it (`verify/post_run.sh`).
- Totals: 151.0 min without clio-core, 62.5 min with. 1,003 arrays and 84 `.mat` files identical between the paths.
- Pages: [verify_performance.md](verify_performance.md), [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md).

## [2026-12-03] test | Warm-cache ingestion and re-analysis

- Re-ingested 41 sessions from the CAE cache into a fresh CTE: 120 s, 3 HTTP requests and 65.6 kB per session.
- Re-ran all checks on local data: 29.5 s from the `.h5` files, 35.6 s from CTE. Identical arrays in 42 of 42.

## [2026-12-03] test | Claim tables (aggregate.py)

- Structure, nominal rates, HR and RR ranges and PRQ hold.
- 1.90% of samples missing in the ECG, respiration, acceleration and temperature channels; 30.07% in SpO2.
- No start time matches Table 5 at GMT+3. `20240108.zip` holds data of 2024-01-13.
- Lead-off channels are 0/1 flags. Largest `t1` to `t2` difference 644 °C.
- Shapiro-Wilk and Spearman values not reproduced from `Variable.mat`.
- Page: [verify_paper_claims.md](verify_paper_claims.md).

## [2026-12-03] query | Why does the port of hr.m not match Variable.mat?

- `verify/investigate.py`: the published threshold of 0.37 gives a mean of 93.7 bpm. Without the threshold the count matches `Variable.mat` (84.4% within 5 bpm).
- `verify/investigate_hr.py`: that counter returns 140 to 158 on white noise and 138 to 180 on synthetic beats of 40 to 90 bpm. `20230901` has a flat lead II and a published mean of 147.6 bpm.
- Filed as [concept-heart-rate-counter.md](concept-heart-rate-counter.md).

## [2026-12-03] query | How large are the gaps, and are they shared across channels?

- 1,574 of 1,750 ECG gaps are under 1 s. Five sessions hold the long ones. All 176 ECG gaps of 1 s or more overlap gaps in acceleration and respiration.
- Filed as [concept-completeness.md](concept-completeness.md).

## [2026-12-03] query | Do sessions share processed files?

- `verify/dupcheck.py`: `20240113/Variable.mat` and `PRQ.mat` are byte-identical to the `20240109` files.

## [2026-12-03] bootstrap | Wiki and repo layout created

- Created the layout (`wiki/`, `raw/`, `cae/`, `verify/`) on the pattern of hyoklee/hedw, in the existing repo hyoklee/nto1.
- Moved the verification scripts and results from the clio-core checkout (`context-assimilation-engine/test/integration/zenodo_para_handcycling/verify/`, untracked there) to `verify/`. The report became [verify_paper_claims.md](verify_paper_claims.md) and [verify_performance.md](verify_performance.md).
- `verify/collect_provenance.sh` copied the run logs, telemetry, runtime config, one OMNI and the authors' scripts out of the working directory `~/hc_verify`, and recorded the environment.

## [2026-12-03] ingest | Zenodo record 23168228 and Crossref record

- `raw/zenodo_23168228.json`: 48 files, 15,423,036,817 bytes, CC BY 4.0, v4.0 of 2026-10-05.
- `raw/crossref_10.1038_s41597-026-08691-1.json`: issued 2026-11-22, CC BY-NC-ND 4.0.
- `raw/h5_structure_20231231.txt` and `raw/h5_structure_20230901.txt`: dataset listings with types and shapes.
- Page: [source-zenodo-23168228.md](source-zenodo-23168228.md).

## [2026-12-03] ingest | Authors' scripts (function.zip)

- `raw/function/hr.m`, `PRQ.m`, `visualize.m`. Read, not run.
- The code uses a one-pass filter, a fixed threshold, `shift_h=2` and 0.67 Hz for SpO2, where the paper says zero phase, adaptive, GMT+3 and 1 Hz.
- Page: [source-authors-code.md](source-authors-code.md).

## [2026-12-03] lint | README types corrected in clio-core

- The README next to the OMNI files in clio-core said every dataset is float64. Fixed on `dev` of hyoklee/core, commit `b74627590`: `t` int64 milliseconds, `v` and `vEng` float32, SpO2 int32, lead-off `la`, `ll`, `ra` as 0/1 flags.
- Updated the limits list in [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md).
