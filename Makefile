PYTHON ?= python
CELLS ?= 2000
INPUT = data/kidney-$(CELLS)-seed42.h5ad
export OMP_NUM_THREADS = 1
export OPENBLAS_NUM_THREADS = 1
export MKL_NUM_THREADS = 1
export NUMBA_NUM_THREADS = 1
export MPLBACKEND = Agg
.PHONY: cpu gpu fetch test chart compare
fetch:
	$(PYTHON) -m kidney_gpu.cli fetch --cells $(CELLS)
cpu: fetch
	$(PYTHON) -m kidney_gpu.cli run --input $(INPUT) --backend cpu --output outputs/cpu-$(CELLS)
	$(PYTHON) -m kidney_gpu.cli chart outputs/cpu-$(CELLS)/benchmark.json --output outputs/benchmark-cpu-$(CELLS).png
gpu: fetch
	$(PYTHON) -m kidney_gpu.cli run --input $(INPUT) --backend gpu --output outputs/gpu-$(CELLS)
compare:
	$(PYTHON) -m kidney_gpu.cli compare outputs/cpu-$(CELLS)/analysis.h5ad outputs/gpu-$(CELLS)/analysis.h5ad --output outputs/agreement-$(CELLS).json
chart:
	$(PYTHON) -m kidney_gpu.cli chart outputs/cpu-$(CELLS)/benchmark.json outputs/gpu-$(CELLS)/benchmark.json --output outputs/benchmark-paired-$(CELLS).png
test:
	$(PYTHON) -m pytest -q
