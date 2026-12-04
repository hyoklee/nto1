This repository is an LLM wiki (see llm-wiki.md) for paper [1] and its dataset [2].

Goals: verify what the paper claims against the dataset by ingesting it with
IOWarp's Context Assimilation Engine (clio-core CAE), and measure the performance
of the verification process with and without clio-core.

When testing clio-core, use the OMNI files and config under cae/ (see cae/README.md)
and the scripts under verify/ (see verify/README.md).
Record every ingest, query, and test run in wiki/log.md and keep wiki/index.md current.

Save all verification codes, scripts, and results in this wiki.

[1] https://doi.org/10.1038/s41597-026-08691-1
[2] https://doi.org/10.5281/zenodo.23168228
