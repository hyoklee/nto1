# nto1

The 3,000 Kilometer Desert Handcycle Study.

An [LLM wiki](llm-wiki.md) for the **N-of-1 para-handcycling dataset**: 42 wearable recordings of one
athlete with paraplegia over seven months of training and endurance racing across Saudi Arabia.
Paper: E. Spinazzola and L. Prono, "An N-of-1 longitudinal and multimodal physiological dataset from
para-handcycling training and endurance competition", *Scientific Data*, 2026,
[doi:10.1038/s41597-026-08691-1](https://doi.org/10.1038/s41597-026-08691-1) (CC BY-NC-ND 4.0).
Data: Zenodo v4.0, [doi:10.5281/zenodo.23168228](https://doi.org/10.5281/zenodo.23168228) (CC BY 4.0).

The repo checks the paper's claims against the dataset, by ingesting every session through IOWarp's
Context Assimilation Engine (clio-core CAE), and measures the verification with and without clio-core.

- `wiki/`: the LLM-maintained knowledge base. Start at [wiki/index.md](wiki/index.md).
- `wiki/CLAUDE.md`: the schema the maintaining agent follows.
- `raw/`: immutable sources: the paper, metadata records, the authors' MATLAB scripts. The session zips are not committed.
- `cae/`: OMNI files and the runtime config for the CAE ingestion.
- `verify/`: the verification scripts, with run results under `verify/results/`.
- `claude.md`: standing instructions for the agent working in this repo.
- `llm-wiki.md`: the pattern this repo follows.

Structure follows [hyoklee/hedw](https://github.com/hyoklee/hedw).
