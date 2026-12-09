# Kidney single-cell analysis with Scanpy

**Ben Niba — Columbia biomedical engineering undergraduate, with prior kidney genetics research.**

What cell populations can we identify in public kidney single-cell RNA-seq data, and where does a reproducible CPU analysis spend its time?

This completed CPU portfolio project provides a tested Scanpy workflow, marker inspection, publication-quality figures, and measured stage runtimes. It is independent work, not affiliated with or endorsed by NVIDIA.

**Status:** Real-data CPU analysis completed. All 10 offline tests passed locally and in [Linux CI](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/runs/48094442703). GPU validation is deferred. The retained RAPIDS path is an optional, unvalidated extension; no GPU result or speedup is claimed.

![CPU checks](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/workflows/cpu.yml/badge.svg)

## Measured results

- Sampled 2,000 of 2,782 source kidney cells; **1,999 passed QC**.
- Selected **2,000 genes** and obtained **16 exploratory Leiden clusters**.
- Marker inspection supports provisional proximal tubule, thick ascending limb, distal tubule, endothelial, and immune populations. These are candidate interpretations, not validated cell labels.
- On Apple M4: **5.271 seconds analysis**, **7.553 seconds including figures/output**, and **1122.5 MiB sampled peak RSS**. This is one run with warmed compilation caches, not a performance distribution or a CPU/GPU comparison.

See the [execution report](results/REPORT.md), [machine-readable measurement](results/cpu-benchmark.json), and [ranked marker evidence](results/top10-markers.csv).

![Measured CPU stage runtimes](results/benchmark-cpu.png)

![Exploratory kidney clusters](results/cpu-umap_clusters.png)

## Reproduce the CPU workflow

Python 3.11; no CUDA or NVIDIA GPU is required. See [setup and troubleshooting](docs/SETUP.md).

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-cpu.lock.txt
pip install --no-deps -e .
make test
make cpu
```

`make cpu` downloads the pinned public source, verifies its checksum, selects up to 2,000 kidney cells with seed 42, then performs QC, filtering, normalization, variable-gene selection, PCA, neighbors, Leiden, UMAP, Wilcoxon marker ranking, and figure export. The ~393 MB archive is deleted after loading to reduce disk usage; the prepared input is cached with a hash manifest. Large files are ignored by Git. No accounts or restricted human data are required.

- [Data provenance, usage terms and citation](docs/DATA.md)
- [Biology and computational tutorial](docs/TUTORIAL.md)
- [CPU setup and troubleshooting; optional GPU instructions](docs/SETUP.md)
- [Executed results and limitations](results/REPORT.md)

For all 2,782 source kidney cells, run `make cpu CELLS=0`. The published measurement uses the 2,000-cell subset; the full-data command is an extension, not an additional published result. Meaningful atlas-scale performance claims require a separately documented larger dataset.

## Outputs

The completed CPU run writes `outputs/cpu-2000/`:

| File | Purpose |
|---|---|
| `analysis.h5ad` | Counts layer, all-gene log expression in `.raw`, embeddings, graph, clusters, marker rankings |
| `benchmark.json` | Input hash, dimensions, parameters, hardware, versions, thread settings, stage/total times and sampled memory |
| `markers.csv` | Exploratory ranked cluster markers, adjusted p-values, fold changes and expression fractions |
| `qc.{png,pdf}` | Pre-filter count, gene and mitochondrial distributions |
| `pca_variance.{png,pdf}` | Explained variance |
| `umap_clusters.{png,pdf}` | Unlabeled exploratory clusters |
| `marker_dotplot.{png,pdf}` | Candidate kidney lineage marker expression and detection fraction |
| `umap_markers.{png,pdf}` | Marker localization |

`make cpu` also generates a stage-runtime chart from its measured JSON. PNG exports are 300 dpi; PDFs preserve vector geometry/text where supported. Selected measured figures are retained in `results/`; datasets and full AnnData outputs are not committed. Export the compact results snapshot after a CPU run with `python scripts/export_cpu_results.py`.

## Portfolio description

> Built and tested a reproducible Scanpy workflow analyzing 1,999 public mouse kidney cells, with quality control, clustering, marker-gene visualization, and instrumented CPU benchmarking; validated with 10 automated tests and Linux CI.

Review provisional annotations, library effects, and QC sensitivity before presenting biological interpretations as established findings. No batch integration, doublet removal, ambient-RNA correction, or donor-level testing is included.

## Optional GPU extension — deferred

The RAPIDS-singlecell implementation and candidate environment remain available for future work. They have not been executed or validated on an NVIDIA GPU and are outside the completed CPU deliverable. GPU setup, timing boundaries, algorithmic differences, and agreement checks are documented in [SETUP.md](docs/SETUP.md) and the [tutorial](docs/TUTORIAL.md). No GPU installation is needed for the CPU commands above.

## Project layout

```text
kidney_gpu/                 CPU workflow, acquisition, timing, plots, CLI; optional GPU path
 tests/                     offline integrity and synthetic CPU integration tests
 docs/                      provenance, tutorial, setup and troubleshooting
 results/                   measured CPU JSON, marker evidence and figures
 scripts/export_cpu_results.py   export compact results after a real CPU run
 requirements-cpu.lock.txt   exact tested CPU dependency versions
 environment-gpu.yml        optional GPU candidate (unvalidated)
 Makefile                   one-command acquisition, CPU analysis and tests
 .github/workflows/cpu.yml   offline Linux CPU test job
```

Code is MIT licensed. Source data have separate [usage terms](docs/DATA.md). Cite Tabula Muris Consortium (2018), DOI [10.1038/s41586-018-0590-4](https://doi.org/10.1038/s41586-018-0590-4), and the exact Figshare release when reusing these data.
