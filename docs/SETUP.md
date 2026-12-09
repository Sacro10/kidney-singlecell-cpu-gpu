# Linux setup and troubleshooting

CPU target: Ubuntu 22.04/24.04, Python 3.11, `git`, `make`, >=8 GB RAM and >=3 GB free disk (environments can need more). CPU functionality was exercised on real data on macOS. A clean Ubuntu 22.04 / Python 3.11 CPU CI run installed the lock and passed all 10 offline tests: [CI evidence](https://github.com/Sacro10/kidney-singlecell-cpu-gpu/actions/runs/48081272958). Linux CI uses synthetic data and a local acquisition fixture; it does not download the full source dataset.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements-cpu.lock.txt
pip install --no-deps -e .
make test
make cpu
```

## Optional future NVIDIA GPU study (deferred)

The published deliverable uses CPU results only. This section is retained as an experimental integration path; CUDA execution is not required for the completed CPU analysis.

Use Linux x86_64, a CUDA 12 compatible NVIDIA driver and supported RAPIDS GPU. Check the [RAPIDS platform requirements](https://docs.rapids.ai/install/) for the selected release and GPU architecture before provisioning; macOS and Apple GPUs cannot execute CUDA. A 16 GB device is a reasonable development target, not a measured minimum. This environment has **not** been resolved or executed here.

The GPU environment separately pins RAPIDS 25.10 and RAPIDS-singlecell 0.13.4; upstream current documentation can describe newer APIs. This code was checked against the pinned wheel's signatures. Use a separate environment so GPU constraints do not silently alter the tested CPU lock.

```bash
conda env create -f environment-gpu.yml
conda activate kidney-gpu
python -m pip install --no-deps -e .
nvidia-smi
python -c 'import cupy as cp; print(cp.cuda.runtime.getDeviceProperties(0))'
make test
make cpu
make gpu
make compare
make chart
```

Run the CPU baseline again on this host. Copy the same prepared input to both runs or let `make fetch` recreate it deterministically. For all available kidney cells:

```bash
make cpu CELLS=0
make gpu CELLS=0
make compare CELLS=0
make chart CELLS=0
```

For repeat measurements without overwriting prior results:

```bash
for backend in cpu gpu; do
  for rep in 1 2 3; do
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMBA_NUM_THREADS=1 \
    python -m kidney_gpu.cli run --input data/kidney-2000-seed42.h5ad \
      --backend "$backend" --output "outputs/${backend}-2000-rep${rep}"
  done
done
python -m kidney_gpu.cli chart outputs/*-2000-rep*/benchmark.json --output outputs/repeated-stages.png
```

The chart shows measured runs separately; it does not calculate or imply a speedup. Retain JSONs when reporting repeats. The conda YAML pins direct packages; it is not a fully solved GPU lock. After successful resolution, save `conda list --explicit > results/gpu-conda-explicit.txt` and `pip freeze > results/gpu-pip-freeze.txt`, record the driver and commit hash, and publish measured JSONs.

## Troubleshooting

- **Disk full:** allow space for the ~393 MB archive, AnnData outputs, environments, compilation caches, and figures. Do not commit `data/`, `outputs/`, or environments. The development Mac had very little free space, so its venv reused cached packages via local hard links; all actual versions are recorded. This is not a clean Linux environment validation. Use a clean environment on Linux.
- **Checksum mismatch:** remove only `data/droplet.zip`, retry the immutable URL, and check whether a proxy returned HTML. Do not bypass the checksum.
- **CUDA import/driver errors:** activate the GPU environment, inspect `nvidia-smi`, and verify platform/driver compatibility. The code never silently falls back to CPU for a GPU run.
- **GPU out of memory:** stop other device jobs and start at 2,000 cells. Keep 2,000 HVGs; changing them changes the benchmark. Sparse covariance PCA can allocate a dense gene covariance matrix.
- **Unexpected clusters:** inspect QC thresholds, source-library composition and marker coexpression. No batch integration or doublet removal is included. Do not rename clusters solely from one gene.
- **HVG/cell agreement failure:** preserve both output files and JSONs; inspect rounding, package versions, and gene filtering. Do not align away a mismatch to make agreement look better.
- **Slow first run:** Numba/CUDA compilation and first-use initialization can be substantial. Label cold/warm measurements; the supplied result includes first-use work inside measured stages.
- **Plots in headless Linux:** Matplotlib uses Agg; no display server is needed. Figures are exported at 300 dpi and PDF text is retained.
