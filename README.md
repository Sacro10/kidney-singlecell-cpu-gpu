# Kidney single-cell analysis: CPU Scanpy and GPU RAPIDS

**Ben Niba — Columbia biomedical engineering undergraduate, with prior kidney genetics research.**

What cell populations can we identify in a public kidney single-cell RNA-seq dataset, and which stages benefit from GPU acceleration?

This portfolio project implements a reproducible mouse kidney workflow and an instrumented CPU/GPU comparison. It emphasizes scientific interpretation, transparent timing boundaries, and communicating where GPU acceleration does and does not help. It is independent work, not affiliated with or endorsed by NVIDIA.

**Status:** CPU workflow executed on real data; all 10 offline tests passed locally and in [Linux CI](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/runs/48081272958); GPU execution pending on NVIDIA hardware. No GPU speedup is claimed. See [measured results](results/REPORT.md) for the completed local run and remaining work.

![CPU checks](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/workflows/cpu.yml/badge.svg)

## Start here

```bash
# Python 3.11, Linux; see docs/SETUP.md for GPU setup
python3.11 -m venv .venv
source .venv/bin/activate
pip install -rrequirements-cpu.lock.txt
pip install --no-deps -e .
make test
make cpu
```

`make cpu` downloads the pinned public source, verifies its checksum, selects up to 2,000 kidney cells with seed 42, then performs QC, filtering, normalization, variable-gene selection, PCA, neighbors, Leiden, UMAP, Wilcoxon marker ranking, and figure export. The ~393 MB archive is deleted after loading to reduce disk usage; the prepared input is cached with a hash manifest. Large files are ignored by Git. No accounts or restricted human data are required.

- [Data provenance, usage terms and citation](docs/DATA.md)
- [Biology and computational tutorial](docs/TUTORIAL.md)
- [Linux setup, exact GPU commands and troubleshooting](docs/SETUP.md)
- [Executed results and limitations](results/REPORT.md)

## Compare on a GPU

On a Linux NVIDIA host, create the supplied environment and run both backends there:

```bash
conda env create -fenvironment-gpu.yml
conda activate kidney-gpu
pip install --no-deps -e .
make test
make cpu
make gpu
make compare
make chart
```

GPU environment resolution and execution are pending. All GPU timing boundaries synchronize the device. Transfer costs are recorded. CPU QC, HVG selection, markers and plotting are deliberately shared. Sparse PCA solvers, graph construction, Leiden optimizers and UMAP implementations differ; matching parameters do not guarantee identical outputs. The tutorial explains these differences and agreement metrics.

Use `CELLS=0` on the Make targets for all 2,782 source kidney cells. This is only a modest increase; meaningful atlas-scale performance claims require an additional, documented larger dataset and scaling study. Do not duplicate cells to inflate a benchmark.

## Outputs

Each `outputs/{cpu,gpu}-2000/` contains:

| File | Purpose |
|---|---|
| `analysis.h5ad` | Counts layer, all-gene log expression in `.raw`, embeddings, graph, clusters, marker rankings |
| `benchmark.json` | Input hash, dimensions, parameters, hardware, versions, thread settings, per-stage/transfer/total times and sampled memory |
| `markers.csv` | Exploratory ranked cluster markers, adjusted p-values, fold changes and expression fractions |
| `qc.{png,pdf}` | Pre-filter count, gene and mitochondrial distributions |
| `pca_variance.{png,pdf}` | Explained variance |
| `umap_clusters.{png,pdf}` | Unlabeled exploratory clusters |
| `marker_dotplot.{png,pdf}` | Candidate kidney lineage marker expression and detection fraction |
| `umap_markers.{png,pdf}` | Marker localization |

`make compare` saves machine-readable agreement metrics; `make chart` draws only completed measured records and refuses mismatched input hashes/parameters. PNG exports are 300 dpi; PDFs preserve vector geometry/text where supported. Selected measured figures are retained in `results/`; datasets and full AnnData outputs are not committed.

## Project layout

```text
kidney_gpu/         acquisition, CPU/GPU workflow, timing, plots, comparison, CLI
tests/             offline integrity, timing/chart and synthetic CPU integration tests
docs/              data terms, tutorial, Linux setup/troubleshooting
results/           actual CPU benchmark JSON and figures; GPU status/report
requirements-cpu.lock.txt   exact tested CPU dependency versions
environment-gpu.yml        candidate pinned GPU environment (not yet solved/tested)
Makefile           one-command acquisition, runs, comparison, charts, tests
.github/workflows/cpu.yml   offline Linux CPU test job
```

Code is MIT licensed. Source data have separate [usage terms](docs/DATA.md). Cite Tabula Muris Consortium (2018), DOI [10.1038/s41586-018-0590-4](https://doi.org/10.1038/s41586-018-0590-4), and the exact Figshare release when reusing these data.
