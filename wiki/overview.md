# Overview

The **N-of-1 para-handcycling dataset** holds 42 recordings of one athlete with paraplegia, made with a Healer wearable between 2023-07-14 and 2024-01-13 during training and an endurance competition across Saudi Arabia *(per descriptor)*. Each session has the device-processed signals in one HDF5 file (ECG, lead-off, respiration, acceleration, two temperatures, SpO2) and two MATLAB files with the authors' per-minute variables. See [source-zenodo-23168228.md](source-zenodo-23168228.md) and [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md).

## Goals of this wiki

1. **Document the dataset:** structure, types, units, time base and quality issues.
2. **Verify the paper:** check each quantitative claim of the data descriptor against the released files ([verify_paper_claims.md](verify_paper_claims.md)).
3. **Selective ingest with CAE:** ingest each session zip from Zenodo through an OMNI file, keeping only the datasets the claims rest on ([cae_web_zip_hdf5.md](cae_web_zip_hdf5.md)).
4. **Measure the cost:** run the same verification with and without clio-core, and compare ([verify_performance.md](verify_performance.md)).

## Status (2026-12-03)

- **Done:**
  - Paper, Zenodo record and the authors' scripts ingested.
  - All 42 sessions run through both paths, in alternating order, on one WSL machine.
  - Claim tables, gap analysis, heart-rate counter tests and duplicate-file check.
- **Headline:**
  - **CAE ingestion is exact.** 1,003 arrays and 84 `.mat` files read back from CTE match a plain `h5py` read by SHA-256.
  - **The verification took 62.5 min with clio-core and 151.0 min without.** The gain is download speed: 8 parallel ranged streams against one `curl` stream.
  - **Structure and summary ranges hold:** 42 sessions (36 training, 6 race), three files per session, exact nominal sample intervals, HR 99 to 179 and RR 23 to 39 in `Variable.mat`, PRQ = HR / RR.
  - **Completeness does not hold:** 1.90% of samples are missing in the ECG, respiration, acceleration and temperature channels, and 30.07% in SpO2 ([concept-completeness.md](concept-completeness.md)).
  - **The heart rate is a peak count with a floor:** the published values match a counter that cannot report under about 100 bpm, and one session lists 148 bpm on a flat ECG ([concept-heart-rate-counter.md](concept-heart-rate-counter.md)).
  - **Timing and labels are off:** no start time matches Table 5 at GMT+3, `20240108.zip` holds data of 2024-01-13, and the `20240113` processed files are copies of `20240109` ([concept-time-base.md](concept-time-base.md)).
- **Open:**
  - A baseline with a parallel downloader, to separate the download gain from the rest.
  - Which respiration rate is right: `Variable.mat` or an independent estimate (they differ by 8.7 breaths per minute on average).
  - The R-peak detector comparison (98.56% match *(per descriptor)*), the temperature correction and the six chest leads were not checked.
  - `README.txt`, `metadata.pdf` and the two example scripts of the Zenodo record are not ingested yet.
