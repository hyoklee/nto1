# Verification: the same checks with and without clio-core

## Question

How long does it take to verify the paper against all 42 sessions, when the data come through clio-core (CAE ingestion, CTE read-back) and when they come through plain tools?

## Method

Each session is verified twice, once per path. The order alternates from session to session, so network drift does not favour one path. Script: [`verify/run_pair.sh`](../verify/run_pair.sh).

| Step | Without clio-core | With clio-core |
|---|---|---|
| Get the data | `curl`, one stream, the whole zip | `clio_cae` with a per-session OMNI; CAE stages the members over 8 ranged streams |
| Unpack | `zipfile` extracts the `.h5` and `.mat` members | the HDF5 assimilator writes the selected datasets to CTE |
| Select | read 24 of the 49 datasets with `h5py` | the OMNI filter selects the same 24, plus both `.mat` files |
| Load | `h5py` | CTE Python bindings, 8 threads |
| Check | [`verify/verify_session.py`](../verify/verify_session.py) | the same code |

Before each clio-core run, that session's entry in the CAE cache is deleted, so both paths download everything. Setup: [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md). Run: 2026-12-03, about 15:50 to 19:25 local time.

## Totals over 42 sessions

15.4 GB of zips, 21.2 GB of `.h5`, 5.8 GB of arrays loaded.

| Stage | Without clio-core | With clio-core |
|---|---|---|
| Download | 8,938 s | 3,671 s (CAE staging) |
| Unpack or assimilate | 93 s | 48 s (23.4 s inside the assimilator) |
| Load arrays | 4.4 s | 9.7 s |
| Compute checks | 22.9 s | 23.5 s |
| **Total** | **9,059 s (151.0 min)** | **3,753 s (62.5 min)** |

| Measure | Value |
|---|---|
| Download rate | 1.72 MB/s (`curl`) against 4.20 MB/s (CAE) |
| Per-session ratio, clio-core / baseline | median 0.47, mean 0.56, range 0.16 to 1.60 |
| Sessions where clio-core was faster | 39 of 42 (Wilcoxon signed-rank p < 0.0001) |
| Ratio for the larger half of the zips, the smaller half | 0.61, 0.44 (medians) |
| Work after the bytes arrive | 120.7 s without, 81.7 s with |

Slower with clio-core: `20231231` (1.60), `20230727` (1.28), `20231105` (1.07). The per-session table is in [`verify/results/logs/aggregate.out`](../verify/results/logs/aggregate.out).

## Repeat runs (no download)

| Run | Without clio-core | With clio-core |
|---|---|---|
| Re-run all checks on local data | 29.5 s (load 3.9 s from the `.h5` files, compute 25.6 s) | 35.6 s (load 9.7 s from CTE, compute 25.9 s) |
| Get the data again | re-download, or keep 21.2 GB of `.h5` | re-ingest 41 sessions from the CAE cache: 120 s, 2.7 MB of traffic |

Scripts: [`verify/post_run.sh`](../verify/post_run.sh), [`verify/reanalyze.sh`](../verify/reanalyze.sh). Records: [`verify/results/reingest.tsv`](../verify/results/reingest.tsv).

## How to read the numbers

- **The speed-up is a download speed-up.** 5,267 of the 5,306 seconds saved are download time.
- **Filtering did not save bytes on the wire.** See the limits in [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md).
- **CTE reads are about twice as slow as `h5py`** for these arrays (9.7 s against 4.4 s). At this size it does not matter.
- **Both paths give the same answers.** Array digests and metrics are identical in 42 of 42 sessions, so the paper findings do not depend on the path.

## Limits and confidence

- **One timing per session per path.** The link to Zenodo is shared and its speed varied between sessions.
- **The baseline downloads over one stream.** A parallel downloader would close most of the gap. That was not measured, so the result says "CAE's built-in fetch against plain `curl`", not "clio-core against the best plain workflow".
- **One machine, one node.** No distributed run.
- The integrity result (bit-exact) is certain. The 2.4 times figure is specific to this link and this baseline.

## Related

- [verify_paper_claims.md](verify_paper_claims.md), [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md), [overview.md](overview.md)
