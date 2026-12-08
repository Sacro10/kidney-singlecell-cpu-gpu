import importlib.metadata as md
import json
import platform
import os
import sys
from datetime import datetime, timezone
import subprocess
import threading
import time
from contextlib import contextmanager
from pathlib import Path
import psutil

class Recorder:
    """Wall time with device barriers; sampled process RSS and device usage."""
    def __init__(self, backend):
        self.cp = None
        if backend == "gpu":
            try:
                import cupy as cp
                if cp.cuda.runtime.getDeviceCount() < 1:
                    raise RuntimeError("No CUDA devices")
                self.cp = cp
            except (ImportError, RuntimeError) as e:
                raise RuntimeError("GPU execution pending: install the Linux GPU environment on an NVIDIA host") from e
        versions = {}
        for dist in md.distributions():
            versions[dist.metadata['Name']] = dist.version
        cpu = platform.processor()
        if platform.system() == 'Darwin':
            cpu = subprocess.check_output(['sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip()
        elif Path('/proc/cpuinfo').exists():
            cpu = next((s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')), cpu)
        try:
            revision = subprocess.check_output(['git','rev-parse','HEAD'], text=True, stderr=subprocess.DEVNULL).strip()
            dirty = bool(subprocess.check_output(['git','status','--porcelain'],text=True))
        except subprocess.CalledProcessError:
            revision, dirty = None, True
        self.result = dict(timestamp_utc=datetime.now(timezone.utc).isoformat(), git_commit=revision,
                           git_dirty=dirty, python=sys.version, command=sys.argv,
                           thread_environment={k:os.environ.get(k) for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMBA_NUM_THREADS']}, schema_version=1, backend=backend, status="running", versions=versions,
                           hardware=dict(cpu=cpu, logical_cpus=psutil.cpu_count(), platform=platform.platform(),
                                         ram_bytes=psutil.virtual_memory().total, gpu=None), stages_seconds={})
        if self.cp:
            props = self.cp.cuda.runtime.getDeviceProperties(0)
            name = props['name']; name = name.decode() if isinstance(name, bytes) else name
            self.result['hardware']['gpu'] = dict(model=name, total_bytes=props['totalGlobalMem'],
                 cuda_runtime=self.cp.cuda.runtime.runtimeGetVersion(), driver=self.cp.cuda.runtime.driverGetVersion())
        self.peak_rss = 0; self.peak_gpu = None; self.stop = threading.Event()
        self.thread = threading.Thread(target=self.sample, daemon=True); self.thread.start()
    def sync(self):
        if self.cp:
            self.cp.cuda.Device(0).synchronize()
    def sample(self):
        while not self.stop.is_set():
            self.peak_rss = max(self.peak_rss, psutil.Process().memory_info().rss)
            if self.cp:
                free, total = self.cp.cuda.runtime.memGetInfo()
                self.peak_gpu = max(self.peak_gpu or 0, total-free)
            self.stop.wait(.02)
    @contextmanager
    def stage(self, name):
        self.sync(); start = time.perf_counter()
        try:
            yield
        finally:
            self.sync(); self.result['stages_seconds'][name] = time.perf_counter()-start
            print(f"{name}: {self.result['stages_seconds'][name]:.3f}s", flush=True)
    def finish(self, path):
        self.stop.set(); self.thread.join()
        self.result['transfer_seconds'] = (sum(v for k,v in self.result['stages_seconds'].items()
            if k.startswith(('host_to_device','device_to_host'))) if self.cp else None)
        self.result["transfer_note"] = "Explicit matrix transfers only; library-internal embedding/graph transfers remain in their algorithm stages"
        self.result.update(status="complete", peak_process_rss_bytes=self.peak_rss,
                           peak_device_used_bytes_sampled=self.peak_gpu,
                           memory_note="20ms sampled RSS; device-wide CUDA used memory includes context/other processes; may miss peaks")
        Path(path).write_text(json.dumps(self.result, indent=2)+"\n")
