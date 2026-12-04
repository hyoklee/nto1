# Index

- [overview.md](overview.md): goals, status, synthesis
- [log.md](log.md): chronological record of ingests, queries and tests
- [CLAUDE.md](CLAUDE.md): schema and workflows

## Sources

| Page | Summary |
|---|---|
| [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md) | Spinazzola & Prono, *Scientific Data* (2026), article in press. 42 sessions, device, processing, Tables 3, 5, 7 and 8, the statistics. CC BY-NC-ND 4.0 |
| [source-zenodo-23168228.md](source-zenodo-23168228.md) | Zenodo v4.0: 48 files, 15.42 GB, CC BY 4.0. Zip members, the 49 HDF5 datasets with types and rates, `Variable.mat`, `PRQ.mat`, known quality issues |
| [source-authors-code.md](source-authors-code.md) | `function.zip`: `hr.m`, `PRQ.m`, `visualize.m`. Where the code differs from the paper's text |

## Concepts

| Page | Summary |
|---|---|
| [concept-time-base.md](concept-time-base.md) | `t` is int64 milliseconds since the Unix epoch. Offsets to Table 5, file-name dates, channel start and end spread |
| [concept-completeness.md](concept-completeness.md) | Expected against delivered samples: 1.90% missing in the 1 Hz to 500 Hz channels, 30.07% in SpO2; gap sizes and the sessions that hold them |
| [concept-heart-rate-counter.md](concept-heart-rate-counter.md) | Per-minute peak counting with a 150-sample minimum distance. Without an amplitude threshold it cannot report under about 100 bpm |
| [concept-prq.md](concept-prq.md) | Pulse-respiration quotient, HR / RR. Verified as a ratio; inherits any HR error |

## CAE experiments

| Page | Summary |
|---|---|
| [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md) | 42 Zenodo zips through `clio_cae`: 24 of 49 datasets per session into CTE, 1,003 arrays bit-exact; staging 4.20 MB/s over 8 ranged streams; assimilation 140 to 1,350 ms per session; filter saves storage, not download |

## Verification

| Page | Summary |
|---|---|
| [verify_paper_claims.md](verify_paper_claims.md) | Claim by claim. Structure, nominal rates, HR and RR ranges and PRQ hold. "No dropped samples", SpO2 coverage, the heart-rate method, start times and durations, Table 3 lead-off and lead II, the 3.46 °C temperature claim and the statistics do not |
| [verify_performance.md](verify_performance.md) | The same verification with and without clio-core: 62.5 min against 151.0 min for 42 sessions; the gain is parallel download; CTE reads twice as slow as `h5py`; a repeat ingestion costs 3 s per session |
