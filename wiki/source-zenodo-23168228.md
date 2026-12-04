# Source: Zenodo record 23168228, "A Longitudinal and Multimodal physiological signals dataset of Para handcycling training and race for SCI Rehabilitation"

- **DOI:** [10.5281/zenodo.23168228](https://doi.org/10.5281/zenodo.23168228) (v4.0, published 2026-10-05). Concept DOI: 10.5281/zenodo.15365514.
- **Creators:** Elisabetta Spinazzola, Luciano Prono.
- **License:** CC BY 4.0.
- **Access:** open. Zenodo serves HTTP range requests, so a zip's directory can be read without downloading the zip.
- **Metadata record:** [`raw/zenodo_23168228.json`](../raw/zenodo_23168228.json) (fetched 2026-12-03).
- **Paper:** [source-paper-nof1-handcycling.md](source-paper-nof1-handcycling.md).

## Files (48 files, 15,423,036,817 bytes)

| File | Count | Size |
|---|---|---|
| `<date>.zip` session archives | 42 | 105 MB (`20230902`) to 875 MB (`20230717`); 15.41 GB in all |
| `function.zip` | 1 | 3,264 bytes; see [source-authors-code.md](source-authors-code.md) |
| `README.txt` | 1 | 10,495 bytes |
| `metadata.pdf` | 1 | 579 kB |
| `Users Manual Healer.pdf` | 1 | 14.7 MB |
| `example_A_personalized_GRU.py`, `example_B_temperature_augmentation.py` | 2 | 15 kB, 10 kB |

Only the session zips and `function.zip` have been read here.

## A session zip

Each zip holds three members under a `<date>/` folder: `<date>.h5`, `Variable.mat`, `PRQ.mat`. True for 42 of 42.

The session dates: 36 training sessions from `20230714` to `20231211`, and 6 race sessions from `20231229` to `20240113`. The list is `HC_SESSIONS` in [`verify/env.sh`](../verify/env.sh).

## `<date>.h5` (measured)

Full listing with shapes: [`raw/h5_structure_20231231.txt`](../raw/h5_structure_20231231.txt).

- **Root attributes:** `_source` = `lifepylib`, `_uuid`, `_version` = `3.0`.
- **Layout:** `/<MODALITY>/<device id>/t` and `/<MODALITY>/<device id>/<channel>/{v,vEng}`. Contiguous, uncompressed, shape `(N, 1)`.
- **Types:** `t` is int64, `v` and `vEng` are float32, the SpO2 `vEng` datasets are int32.
- **Count:** 49 datasets in 41 sessions; 44 in `20230901`, which has no `SPO2` group ([`raw/h5_structure_20230901.txt`](../raw/h5_structure_20230901.txt)).
- **Sizes:** the 42 `.h5` files total 21.2 GB. The 24 datasets the verification reads total 5.8 GB.

| Group | Datasets | Median sample interval | Samples over 42 sessions |
|---|---|---|---|
| `/ELECTROCARDIOGRAM_8_CH/<id>` | `t`; `l1`, `l2`, `v1` to `v6`, each with `v` and `vEng` | 2 ms | 262,505,826 |
| `/ACCELEROMETER_3D/<id>` | `t`; `x`, `y`, `z`, each with `v` and `vEng` | 10 ms | 52,501,242 |
| `/RESPIRATION_3_CH/<id>` | `t`; `abd/vEng`, `trx/vEng`, `xif/vEng` | 20 ms | 26,250,609 |
| `/ECG_LEAD_OFF_8_CH/<id>` | `t`; `la`, `ll`, `ra`, `v1` to `v6`, each `vEng` | 1000 ms | 524,964 |
| `/TEMPERATURE/0x00000001` (`t1`), `/TEMPERATURE/0x0268fe4f` (`t2`) | `t`, `0/v`, `0/vEng` in each | 1000 ms | 524,964 each |
| `/SPO2/<id>` | `t`; `spo2_eng`, `spo2_perfusion_eng`, `spo2_quality_eng`, `spo2_status_eng`, each `vEng` | 1000 ms | 340,728 (41 sessions) |

Time base: see [concept-time-base.md](concept-time-base.md).

## `Variable.mat` and `PRQ.mat` (measured)

- `Variable.mat` is a MATLAB v5 file holding one `table`. Columns: `hr`, `rr`, `Spo2`, `T2`, `T1`, `Az`. Session `20230901` has no `Spo2` column. [`verify/mat_table.py`](../verify/mat_table.py) decodes the table.
- One row per minute. 8,834 rows in all, against 8,731 whole minutes of ECG. Rows equal whole ECG minutes in 41 of 42 sessions.
- `PRQ.mat` holds one vector, equal to `hr ./ rr` in 42 of 42 sessions ([concept-prq.md](concept-prq.md)).
- The paper says excluded samples are not included in `Variable.mat` *(per descriptor)*. The row counts show no minute was dropped.

## Known quality issues (measured)

| Issue | Detail | Page |
|---|---|---|
| Missing samples | 1.90% in ECG, respiration, acceleration, temperature and lead-off; 30.07% in SpO2 | [concept-completeness.md](concept-completeness.md) |
| No SpO2 | `20230901` has no `SPO2` group | [verify_paper_claims.md](verify_paper_claims.md) |
| Flat ECG | Lead II of `20230901` is flat for all 555 minutes; `20230717` stays under 0.1 mV | [concept-heart-rate-counter.md](concept-heart-rate-counter.md) |
| Wrong date | `20240108.zip` holds 2024-01-13, 06:04 to 08:03 UTC | [concept-time-base.md](concept-time-base.md) |
| Duplicate files | `20240113/Variable.mat` and `PRQ.mat` are byte-identical to the `20240109` files | [verify_paper_claims.md](verify_paper_claims.md) |
| Temperature sensor | 20 sessions flagged in Table 5; three more have no `t1` sample in 34 to 42 °C | [verify_paper_claims.md](verify_paper_claims.md) |
| Lead-off channels | Hold 0/1 flags, not mV; all zero in 14 sessions | [verify_paper_claims.md](verify_paper_claims.md) |

## Related

- [cae_web_zip_hdf5.md](cae_web_zip_hdf5.md): how CAE ingests these zips
- [source-authors-code.md](source-authors-code.md)
