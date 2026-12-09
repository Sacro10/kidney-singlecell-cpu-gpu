# Kidney single-cell analysis with Scanpy

**Ben Niba — Columbia biomedical engineering undergraduate, with prior kidney genetics research.**

What cell populations can we identify in a public kidney single-cell RNA-seq dataset, and how can we make the analysis reproducible and its computational costs transparent?

This portfolio project presents a completed, reproducible mouse kidney analysis using Scanpy on a CPU. It emphasizes scientific interpretation, measured computational costs, and transparent limitations. An experimental RAPIDS-singlecell backend is retained for optional future validation; this project does not contain a completed CPU/GPU comparison. It is independent work, not affiliated with or endorsed by NVIDIA.

**Status:** CPU workflow executed on real data; all 10 offline tests passed locally and in [Linux CI](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/runs/48081272958); The published study uses CPU results only. GPU evaluation is deferred; no GPU execution or speedup is claimed. See [measured results](results/REPORT.md) for the completed local run and remaining work.

![CPU checks](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/workflows/cpu.yml/badge.svg)

## Published CPU results

The measured Apple M4 run sampled 2,000 public Tabula Muris kidney cells and retained **1,999 cells** after QC. Analysis used **2,000 selected genes** and produced **16 exploratory Leiden clusters**. Analysis wall time was **5.271 s**, or **7.553 s** including figures and AnnData writing, with **1,122.5 MiB** sampled peak process RSS.

These timings are one local functionality measurement after earlier development runs, with compilation caches warmed—not a repeated performance benchmark. Candidate proximal tubule, thick ascending limb, distal convoluted tubule, endothelial and immune populations are supported provisionally by marker inspection; some clusters remain unresolved. Labels require independent biological review.

![Measured CPU clusters](results/cpu-umap_clusters.png)

Read the [measured report and marker evidence](results/REPORT.md) for timing boundaries, confounding factors, figures and interpretation limits.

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

## Optional future work: GPU comparison (not executed)

The CPU study above is the current deliverable. CUDA work is deferred and is not required to reproduce it. The following is an unvalidated future path, not a completed comparison. On a compatible Linux NVIDIA host:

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
environment-gpu.yml        optional candidate GPU environment (not yet solved/tested)
Makefile           one-command acquisition, runs, comparison, charts, tests
.github/workflows/cpu.yml   offline Linux CPU test job
```

Code is MIT licensed. Source data have separate [usage terms](docs/DATA.md). Cite Tabula Muris Consortium (2018), DOI [10.1038/s41586-018-0590-4](https://doi.org/10.1038/s41586-018-0590-4), and the exact Figshare release when reusing these data.
