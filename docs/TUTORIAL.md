# From kidney counts to a measured atlas workflow

Ben Niba • Columbia biomedical engineering undergraduate • prior kidney genetics research

The completed study asks which cell populations can be distinguished in public mouse kidney single-cell RNA-seq data and measures CPU computational costs. GPU acceleration is an optional future question; no GPU execution or speedup has been measured. This is an exploratory workflow and engineering comparison, not a new kidney atlas or clinical study.

1. Run `make cpu`. Inspect `qc.pdf`: cells with fewer than 200 detected genes or more than 20% mitochondrial counts are excluded; genes must occur in at least three surviving cells. These are starting thresholds, not universal kidney standards. Mitochondrial fractions can reflect cell stress and biological differences. Check sensitivity before drawing conclusions. The source has already called cells; ambient RNA and doublets are not corrected here.
2. Each cell is normalized to 10,000 counts and log1p transformed. Raw counts remain in a layer; all retained log-normalized genes are retained in `.raw` for marker inspection. Seurat-flavor dispersion selection chooses approximately 2,000 variable genes on the CPU in both workflows. No covariate regression, scaling, or batch correction is performed. This makes the comparison easier to audit but leaves library effects as a possible explanation for clusters.
3. Centered PCA computes 30 components. Exact Euclidean brute-force searches construct 15-neighbor graphs in both paths. Leiden resolution 0.5 generates exploratory partitions. UMAP is a visualization of local relationships; its distances and island sizes do not establish cell lineages, abundance, or biological separation.
4. Inspect `marker_dotplot.pdf`, `umap_markers.pdf`, and `markers.csv` together. Candidate panels include Lrp2/Slc34a1 (proximal tubule), Umod/Slc12a1 (loop of Henle), Slc12a3 (distal tubule), Aqp2 (collecting duct principal cells), Atp6v1b1 (intercalated cells), Nphs1/Nphs2 (podocytes), Pecam1/Kdr (endothelium), and Ptprc/Cd3d/Lyz2 (immune populations). Marker references: [renal tubule nomenclature](https://pmc.ncbi.nlm.nih.gov/articles/PMC6683720/) and a [primary mouse kidney single-cell study](https://pmc.ncbi.nlm.nih.gov/articles/PMC8050063/). These are hypotheses for review, not automatic labels; absence from a small subset does not establish biological absence. Compare several positive markers, incompatible markers, library identity and the consortium's published annotations before assigning labels. Mixed markers may indicate doublets or ambient RNA.
5. Wilcoxon rankings compare each cluster against the rest using all retained genes, with Scanpy's default Benjamini–Hochberg adjustment. Clustering and ranking reuse the same cells: p-values are exploratory and do not establish independent differential expression. Donor-aware validation would be needed for condition comparisons. This project has no case/control claim.

## What is comparable, and what differs?

| Stage | CPU | GPU | Interpretation |
|---|---|---|---|
| QC/filtering | Scanpy | Same CPU code | Explicitly shared; no GPU speedup claim |
| Normalization/log1p | Scanpy | RAPIDS-singlecell/CuPy | Same target sum; floating-point reduction order differs |
| HVG selection | Scanpy Seurat flavor | Same CPU code after transfer | Same method, with possible rounding at selection boundaries |
| PCA | Sparse ARPACK | Sparse covariance eigendecomposition | Centered, unscaled, float32 output; signs/degenerate subspaces can differ |
| Neighbors | sklearn brute force | RAPIDS brute force | Same metric and requested k; tie handling and fuzzy connectivity construction can differ |
| Leiden | igraph | cuGraph | Same resolution/seed/iteration cap, different optimizers; iteration semantics are not identical |
| UMAP | umap-learn | cuML | Same seed, random initialization, epochs/min_dist/spread; different optimization kernels |
| Markers/figures | Scanpy/Matplotlib | Same CPU code after transfer | Included in total runtime, not accelerated |

No GPU result is expected to be bitwise identical. `make compare` requires the same source hash, parameters, cell order and selected genes, checks log expression within tolerance, and reports ARI, normalized mutual information, PCA-neighbor overlap, and a top-marker union Jaccard. Low ARI or overlap (<0.5) is flagged for review, not proof of incorrect biology. A gene-set mismatch is a hard diagnostic stop. Marker union overlap is coarse and cannot validate cell labels; manual lineage review remains necessary.

## How to tell whether a GPU helps

Use CPU and GPU on the **same Linux host**, with identical input and thread limits. The included Mac CPU measurement is a functionality baseline, not a paired GPU speedup baseline. Run multiple fresh processes with unique output directories; retain every JSON, summarize median and spread, and report cold first-use versus warmed runs separately. Current CLI runs include first-use JIT/allocator effects. Do not silently discard slow runs.

GPU operations are synchronized immediately before and after every timed stage. Explicit matrix transfers are named stages, including the round trip for shared HVG selection. RAPIDS also returns some embeddings/graphs to host internally; those transfers remain inside their algorithm stage. `transfer_seconds` sums only explicit transfer stages and is not an isolated measurement of every PCIe transfer. `analysis_seconds` includes reading and marker ranking but excludes plotting/output; `total_seconds` also includes plotting/output. Initialization/imports and acquisition are outside both. Per-stage durations do not sum exactly to total because orchestration is included only in total. Package versions, hardware, input SHA-256 and parameters accompany each result.

GPU peak memory is sampled device-wide used memory, including context and other processes; CPU RSS is process resident memory, excluding child processes. Both are sampled every 20 ms and can miss transient peaks. Neither is a precise allocator peak or a fair unified-memory comparison. CPU transfer timing and GPU memory are absent/null rather than invented zero measurements.

PCA, neighbor search and embeddings are plausible GPU beneficiaries at scale; this is a hypothesis until measured. Transfers and launch overhead can dominate small datasets. Covariance PCA uses memory proportional to genes squared; brute-force neighbors have quadratic work in cell count. The full kidney dataset is the next scaling run, not a synthetic expansion. An atlas-scale extension should consider approximate search/out-of-core methods and describe the changed comparison. More cells do not eliminate confounding or annotation uncertainty.
