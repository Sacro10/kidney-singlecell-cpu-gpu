# Data provenance and usage

**Source:** Tabula Muris Consortium (2018), *Single-cell transcriptomics of 20 mouse organs creates a Tabula Muris*, Nature 562, 367–372. DOI: https://doi.org/10.1038/s41586-018-0590-4. Raw sequencing accession: GSE109774.

This project uses the kidney 10x droplet count matrices in the immutable Figshare release https://doi.org/10.6084/m9.figshare.5968960.v2 (file ID 10700167). The download is 392,670,694 bytes, including other organs. Only three kidney matrices are read. No archive paths are extracted to disk. The matrices contain genes × called cell barcodes, not raw FASTQs and not a fresh cell-calling analysis.

**Terms:** The Figshare API returns an empty license field for this release. Do not interpret that as CC BY. CZ Biohub's own [data-use statement](https://github.com/czbiohub-sf/tabula-muris/blob/master/tabula-muris-on-aws.md#license) says: “There are no restrictions on the use of data received from the Chan Zuckerberg Biohub, unless expressly identified prior to or at the time of receipt.” Cite the consortium and distinguish this statement from the MIT license on this project's code. No data are redistributed in Git.

Acquisition verifies the publisher's MD5 (`54b906fda6d1deca563860de75412527`), then records SHA-256, source members, requested and available cell counts, seed, and output hash. MD5 detects accidental corruption; it is not a security guarantee. The SHA-256 is recorded after download rather than represented as an independently published checksum.

`make fetch` pools kidney libraries and selects up to 2,000 cells without replacement with NumPy seed 42, before QC. `make fetch CELLS=0` keeps all kidney cells. A uniform subset can miss rare populations. Sample/library identity is retained in `obs.source_file`; barcodes are prefixed to prevent cross-library collisions. Gene symbols are made unique deterministically. Inspect sample composition before interpreting clusters. These are mouse cells, not human tissue, disease cohorts, or patient-level replication.

The verified archive is removed after loading; the prepared file and manifest are reused on subsequent runs. Download once: `python -m kidney_gpu.cli fetch --cells 2000`. Keep the resulting `.h5ad` and sidecar `.json` identical for paired CPU/GPU runs; copying them to a GPU host avoids any data-selection drift. Downloads, preparation, package imports, and GPU initialization are outside the analysis timer; read/validation, analysis, figures, and output writing are inside total runtime.
