# verify/: checking the paper against the dataset, with and without clio-core

Each session is verified twice and timed. The baseline is `curl` + `zipfile` + `h5py`. The clio-core
path is `clio_cae` + a read back from CTE. Both paths feed the same checks in `verify_session.py`.
Findings: [wiki/verify_paper_claims.md](../wiki/verify_paper_claims.md).
Timings: [wiki/verify_performance.md](../wiki/verify_performance.md).

## Files

| File | Purpose |
|---|---|
| `env.sh` | Paths, the 42 session dates, generators for the OMNI and the runtime config, runtime start and stop |
| `run_pair.sh` | The paired run: one session at a time, both paths, alternating order, resumable |
| `verify_session.py` | Loads a session (`--mode h5` or `--mode cte`) and computes the per-session checks as JSON |
| `mat_table.py` | Reads the MATLAB `table` stored in `Variable.mat`, and `PRQ.mat` |
| `aggregate.py` | Claim tables and timing summary over all sessions; writes `results/summary.json` |
| `post_run.sh`, `reanalyze.sh` | Second ingestion from the CAE cache, and re-analysis without downloads |
| `investigate.py` | Gap sizes per session, variants of the authors' `hr.m`, date checks |
| `investigate_hr.py` | What the no-threshold peak counter can output; comparison with an autocorrelation rate |
| `dupcheck.py` | Finds sessions that share the same `Variable.mat` or `PRQ.mat` |
| `collect_provenance.sh` | Copies run records into the repo and saves the metadata records under `raw/` |
| `check_links.sh` | Wiki lint: relative links resolve, every page is in `wiki/index.md` |
| `explore_cte.py`, `pilot_explore.sh`, `pilot_pair.sh`, `progress.sh` | Pilot and progress helpers |
| `_run.sh` | Runs a Python script with the environment of `env.sh` |

## Results: `results/`

| Path | Content |
|---|---|
| `h5/<date>.json`, `cte/<date>.json` | Per-session timing, array digests and metrics, one file per path |
| `re_h5/`, `re_cte/` | The same checks re-run on data already local |
| `summary.json` | Output of `aggregate.py` |
| `investigate.json`, `investigate_hr.json` | Output of the follow-up scripts |
| `reingest.tsv` | Second ingestion of 41 sessions from the CAE cache |
| `telemetry.jsonl` | CAE telemetry, one record per assimilated HDF5 file |
| `environment.txt` | Machine, clio-core commit and library versions |
| `logs/` | Run logs and the printed tables |
| `mat_h5/`, `mat_cte/` | Copies of the authors' `.mat` files from both paths. Not committed |

## Run

The scripts run in Linux (here WSL Ubuntu 26.04). Working data goes to `$HC_WORK`, default `~/hc_verify`
(26 GB after a full run).

```bash
pip install --target ~/hc_verify/pydeps --no-deps scipy   # if the clio Python has no scipy
bash verify/run_pair.sh file                # all 42 sessions, both paths (about 3.5 hours)
bash verify/run_pair.sh file 20231231       # one session
bash verify/post_run.sh                     # warm-cache ingestion and re-analysis
bash verify/_run.sh aggregate.py
bash verify/_run.sh investigate.py
bash verify/_run.sh investigate_hr.py
bash verify/_run.sh dupcheck.py
```

The runtime started by `run_pair.sh` dies when the calling shell exits. Anything that reads from CTE
must run in the same shell session as the ingestion.
