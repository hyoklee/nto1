# cae/: clio-core CAE ingestion of the para-handcycling dataset

Each session is a zip on Zenodo. CAE reads it as a web archive (`https://` source, `format: hdf5`):
it fetches the zip directory and the selected members with HTTP range requests, runs the `.h5` member
through the HDF5 assimilator (one CTE tag per dataset), and stores `.mat` members as binary blobs.
Results are in [wiki/cae_web_zip_hdf5.md](../wiki/cae_web_zip_hdf5.md).

## Files: `handcycling/`

| File | Purpose |
|---|---|
| `para_handcycling_omni.yaml` | All 42 sessions, every `.h5` and `.mat` member, every dataset. From clio-core `dev` (`43eff0930`) |
| `para_handcycling_race_20231231_omni.yaml` | One race session, 27 of 49 datasets (limb leads, respiration, SpO2, temperature, acceleration, time vectors). From clio-core `dev` |
| `verify_20231231_omni.yaml` | The per-session OMNI the verification used: 24 of 49 datasets (`*/t`, `*/vEng`, without `v1` to `v6`) plus both `.mat` files. `verify/env.sh` generates one per session |
| `clio_config_file_tier.yaml` | Single-node runtime of the verification: CTE with a 32 GB file tier, plus CAE. `verify/env.sh` generates it |

The first two files are copies. The originals stay in clio-core under
`context-assimilation-engine/test/integration/zenodo_para_handcycling/`.

## Build

clio-core `dev` with HDF5 enabled (`-DCLIO_CORE_ENABLE_HDF5=ON`). The runs here used commit `43eff0930`
in WSL Ubuntu 26.04, with the Python bindings `clio_cte_core_ext` in `build/bin`.

## Run

```bash
export CLIO_SERVER_CONF=$PWD/cae/handcycling/clio_config_file_tier.yaml   # edit the two paths first
clio_run start --fresh &
export CLIO_CAE_TELEMETRY=/tmp/cae_telemetry.jsonl    # one record per HDF5 file
clio_cae cae/handcycling/verify_20231231_omni.yaml
clio_run stop
```

Staged members live under `$CAE_DATAVERSE_CACHE` and a later run reuses them.
`clio_cae` returns before the assimilation finishes, so wait for the telemetry record.
For all 42 sessions with timing, use `verify/run_pair.sh` (see [verify/README.md](../verify/README.md)).
