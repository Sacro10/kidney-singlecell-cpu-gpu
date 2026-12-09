# Measured CPU execution — 8 December 2026

The real Tabula Muris kidney workflow completed on **Apple M4**, macOS, Python 3.11. It sampled 2,000 of 2,782 source kidney cells with seed 42. QC retained **1,999 cells**; PCA used **2,000 selected genes**, yielding **16 exploratory Leiden clusters**. This is an engineering/biology demonstration, not a validated new atlas.

Analysis wall time: **5.271 seconds**. Total including figures and AnnData writing: **7.553 seconds**. Sampled peak process RSS: **1122.5 MiB**. These are a single local functionality measurement after earlier development runs, with compilation caches warmed; no performance distribution or speedup is claimed. The test suite was not running alongside this recorded run. Other system activity was not controlled.

Recorded code commit: `a6cf7a7e103fd142b4f6c4691c8ffacbcfced0bc`; dirty tree at measurement: `False`. Later report/export changes and GPU-only import placement do not change the measured CPU operations. All installed package versions, input hash and exact thread environment are in [cpu-benchmark.json](cpu-benchmark.json). GPU memory and transfer time are null for this CPU run. Downloads, imports and backend initialization are outside the timer.

| Measured stage | Seconds |
|---|---:|
| `load_validate` | 0.103 |
| `qc_filter_shared_cpu` | 0.178 |
| `normalize_log1p` | 0.017 |
| `hvg_shared_cpu` | 0.040 |
| `pca` | 0.046 |
| `neighbors` | 1.884 |
| `leiden` | 0.251 |
| `umap` | 1.055 |
| `markers_shared_cpu` | 1.693 |
| `figures_and_write` | 2.282 |

![Measured CPU stages](benchmark-cpu.png)

## What populations are supported by this run?

The following are **provisional manual interpretations** of measured [ranked markers](top10-markers.csv) and the [candidate-marker dotplot](cpu-marker_dotplot.png), using the [marker references](../docs/TUTORIAL.md). They are not validated labels, nor 16 distinct established cell types.

| Clusters | Candidate interpretation | Evidence inspected |
|---|---|---|
| 3, 4, 7, 13, 14, 15 | Proximal tubule populations | Lrp2/Slc34a1 expression; transport/metabolic markers among rankings |
| 6, 9 | Thick ascending limb | Umod and Slc12a1 coexpression and ranking |
| 11 | Distal convoluted tubule | Strong Slc12a3, with distal transporter signatures |
| 5, 12 | Endothelial populations | Pecam1/Kdr expression; Emcn/Egfl7 among cluster 5 rankings |
| 1, 10 | Immune populations | Ptprc; cluster 10 additionally C1qa/C1qb/C1qc, Cd74 and Lyz2 |
| 0, 2, 8 | Unresolved in this first pass | Require a broader marker panel and review of source-library effects |

No podocyte or collecting-duct population is confidently assigned in this first pass. Low or absent panel signal in this subset does not establish absence in the organ. Umod is also broadly detected at low levels, so ambient RNA is a plausible caveat. Inspect combinations and magnitude, not a single positive dot. Candidate interpretations and cluster numbers are specific to this measured input and software environment.

![Unlabeled clusters](cpu-umap_clusters.png)

![Candidate marker panel](cpu-marker_dotplot.png)

The [cluster/library counts](cluster-library-counts.csv) are included to inspect technical confounding. Neither batch integration, doublet removal, ambient-RNA correction, donor-level testing nor reference annotation transfer was performed. Independent review is still needed before presenting these interpretations as established findings.

## Commands actually exercised locally

```bash
make fetch PYTHON=.venv/bin/python
make test PYTHON=.venv/bin/python
make cpu PYTHON=.venv/bin/python
.venv/bin/python -m pip check
```

The offline suite passed **10 tests**, including synthetic end-to-end CPU analysis, integrity failures, an offline acquisition fixture, measured-chart validation, and identity comparison. GPU invocation was checked to fail explicitly on this non-CUDA host; it did not generate a measurement. A [clean Ubuntu 22.04 CI run](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/runs/48081272958) installed the pinned CPU dependencies and passed all 10 offline tests (40.79 seconds). The real-data measurement above remains a macOS run.

## Current scope and remaining review

The published project is the completed CPU analysis. GPU evaluation is deferred and is not required for this CPU deliverable. Before presenting biological labels as established findings, review marker combinations, source-library effects, rare populations and QC sensitivity with an independent domain reviewer. Timing claims remain limited to the single recorded local run.

## Optional future GPU study

1. Resolve and execute the candidate GPU environment on Linux NVIDIA hardware; publish its explicit package lock and driver version.
2. Run both backends on the same host and exact prepared input, repeat measurements, inspect agreement metrics and marker consistency, and retain all JSONs.
3. Run all 2,782 kidney cells (`CELLS=0`); for a meaningful scaling claim, add a separately documented larger kidney cohort rather than duplicating cells.
4. Review provisional biology, source-library effects, rare populations and QC sensitivity, ideally with a kidney researcher.

Describe the current project as a reproducible Scanpy CPU analysis with measured runtime and exploratory kidney population interpretation. The implemented GPU path remains experimental and unvalidated. Do not claim GPU acceleration results until measured. Exact GPU commands are in [SETUP.md](../docs/SETUP.md).
