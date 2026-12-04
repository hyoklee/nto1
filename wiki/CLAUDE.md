# N-of-1 Para-handcycling Wiki: Schema

This wiki documents the N-of-1 para-handcycling dataset: 42 wearable recordings of one athlete with paraplegia, July 2023 to January 2024 (paper doi:10.1038/s41597-026-08691-1; data doi:10.5281/zenodo.23168228). It covers three things:
- the dataset itself;
- a check of the paper's claims against the data;
- how IOWarp's Context Assimilation Engine (clio-core CAE) ingests the data, and what that costs compared with plain tools.

The LLM maintains every file under `wiki/`. Raw sources are never modified:
- the paper (`../raw/paper.pdf`);
- the Zenodo files (session zips, `function.zip`, `README.txt`, `metadata.pdf`, the device manual);
- the metadata records in `../raw/`.

The session zips and their extracted members are not committed (see `../.gitignore`). They are re-downloaded from Zenodo, or reused from the CAE cache in the working directory.

## Directory layout

```
wiki/
  CLAUDE.md          ← this file (schema)
  index.md           ← catalog of all wiki pages
  log.md             ← append-only event log
  overview.md        ← high-level synthesis
  source-*.md        ← one page per raw source (paper, Zenodo record, authors' scripts)
  concept-*.md       ← reusable concept / entity pages
  cae_*.md           ← CAE / OMNI ingestion experiments and their results
  verify_*.md        ← verification runs (code in ../verify/, results in ../verify/results/)
```

## Page conventions

- Use GitHub-flavored markdown. Link between pages with `[text](file.md)`.
- Every `source-*.md` page lists:
  - provenance (DOI or URL), license and access conditions;
  - for data files: groups and datasets with units, type, time base and record count;
  - known quality issues.
- Every `concept-*.md` page lists: definition, where it appears (which sources), related concepts.
- Every `cae_*.md` page lists:
  - platform, clio-core commit, OMNI file used;
  - what was verified and how;
  - timings;
  - any bugs or limits found.
- Every `verify_*.md` page lists:
  - the question;
  - the method and the scripts;
  - results as tables, with the paper's value next to the measured one;
  - what was not checked, and how confident each finding is.
- Numbers come from the source or from a run recorded in `log.md`, never from memory.
- Mark claims taken from the paper or the dataset description, rather than measured here, with *(per descriptor)*.
- A finding that contradicts the paper states the measurement and the script that produced it. It does not guess at the cause.

## Workflows

### Ingest a source
1. Save the immutable source (or its metadata record) under `../raw/`.
2. Write or update `source-<name>.md`. Update the `concept-*.md` pages it touches.
3. Update `index.md` and append to `log.md`.

### Run a CAE ingestion test
1. Build clio-core `dev` with HDF5 enabled (see `../cae/README.md`).
2. Write or reuse an OMNI file with an `https://` zip source, `format: hdf5`, and a `dataset_filter` (`*.zip/<member>` for zip members, `hdf5:<glob>` for datasets).
3. Run it with `clio_run` and `clio_cae`. Wait for the telemetry record. Compare the arrays read back from CTE with an `h5py` read by SHA-256.
4. File the result as `cae_<topic>.md` and log it.

### Run a verification
1. Run `../verify/run_pair.sh` for the sessions, then `../verify/_run.sh aggregate.py`.
2. Put the paper's value and the measured value side by side. Keep the per-session JSON under `../verify/results/`.
3. File the result as `verify_<topic>.md` and log it with kind `test`.

### Answer a query
1. Read `index.md`, then the relevant pages.
2. Write the answer with page citations. If it is worth keeping, file it as a page and log the query.

### Lint
Check for:
- orphan pages;
- stale claims;
- contradictions between pages;
- concepts that are mentioned but have no page.

## Log entry format

`## [YYYY-MM-DD] <kind> | <title>`, where kind is one of `bootstrap`, `ingest`, `query`, `test`, `lint`.
