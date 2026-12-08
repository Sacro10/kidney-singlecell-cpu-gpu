from pathlib import Path
import time
import numpy as np
import scanpy as sc
from sklearn.neighbors import KNeighborsTransformer
from .benchmark import Recorder
from .data import validate, digest
from .plots import figures

PARAMS = dict(seed=42, min_genes=200, min_cells=3, max_mito_pct=20,
              target_sum=10000, hvg=2000, pcs=30, neighbors=15, resolution=.5, epochs=300)

def run(input_path, output, backend="cpu"):
    out = Path(output); out.mkdir(parents=True, exist_ok=True)
    rec = Recorder(backend)
    if backend == 'gpu':
        try:
            import rapids_singlecell as rsc  # initialize backend outside the analysis timer
        except Exception:
            rec.stop.set(); rec.thread.join()
            raise
    start = time.perf_counter()
    rec.result.update(input_sha256=digest(input_path), parameters=PARAMS, input_path=str(input_path))
    try:
        with rec.stage('load_validate'):
            a = sc.read_h5ad(input_path); validate(a)
            rec.result['input_shape'] = list(a.shape)
        with rec.stage('qc_filter_shared_cpu'):
            a.var['mt'] = a.var_names.str.lower().str.startswith('mt-')
            sc.pp.calculate_qc_metrics(a, qc_vars=['mt'], percent_top=None, log1p=False, inplace=True)
            qc = a.obs.copy()
            a = a[(a.obs.n_genes_by_counts >= PARAMS['min_genes']) & (a.obs.pct_counts_mt <= PARAMS['max_mito_pct'])].copy()
            sc.pp.filter_genes(a, min_cells=PARAMS['min_cells'])
            if min(a.shape) <= 31:
                raise ValueError('Too few cells/genes after QC for 30 PCs')
            a.layers['counts'] = a.X.copy()
        ops = sc
        if backend == 'gpu':
            ops = rsc
            with rec.stage('host_to_device'):
                rsc.get.anndata_to_GPU(a)
        with rec.stage('normalize_log1p'):
            ops.pp.normalize_total(a, target_sum=PARAMS['target_sum'])
            ops.pp.log1p(a)
        if backend == 'gpu':
            with rec.stage('device_to_host_for_hvg'):
                rsc.get.anndata_to_CPU(a)
        with rec.stage('hvg_shared_cpu'):
            sc.pp.highly_variable_genes(a, n_top_genes=PARAMS['hvg'], flavor='seurat')
            a.raw = a.copy()  # all retained genes, normalized log expression
            a = a[:, a.var.highly_variable].copy()
        if backend == 'gpu':
            with rec.stage('host_to_device_hvg'):
                rsc.get.anndata_to_GPU(a)
        with rec.stage('pca'):
            ops.pp.pca(a, n_comps=PARAMS['pcs'], zero_center=True,
                       svd_solver='arpack' if backend == 'cpu' else 'covariance_eigh', random_state=42)
        with rec.stage('neighbors'):
            kw = dict(n_neighbors=15, n_pcs=30, use_rep='X_pca', metric='euclidean', random_state=42)
            if backend == 'cpu':
                kw['transformer'] = KNeighborsTransformer(n_neighbors=15, mode='distance', algorithm='brute', metric='euclidean', n_jobs=1)
            else:
                kw['algorithm'] = 'brute'
            ops.pp.neighbors(a, **kw)
        with rec.stage('leiden'):
            kw = dict(resolution=.5, random_state=42, n_iterations=100, key_added='leiden')
            if backend == 'cpu':
                kw.update(flavor='igraph', directed=False)
            ops.tl.leiden(a, **kw)
        with rec.stage('umap'):
            ops.tl.umap(a, min_dist=.5, spread=1., maxiter=300, init_pos='random', random_state=42)
        if backend == 'gpu':
            with rec.stage('device_to_host_final'):
                rsc.get.anndata_to_CPU(a)
        with rec.stage('markers_shared_cpu'):
            if a.obs.leiden.nunique() > 1:
                sc.tl.rank_genes_groups(a, 'leiden', method='wilcoxon', use_raw=True, pts=True)
                sc.get.rank_genes_groups_df(a, group=None).to_csv(out/'markers.csv', index=False)
            else:
                a.uns['marker_status'] = 'Skipped: only one cluster; no valid cluster-versus-rest contrast'
                (out/'markers.csv').write_text('group,names,scores,logfoldchanges,pvals,pvals_adj\n')
        rec.sync()
        rec.result.update(analysis_seconds=time.perf_counter()-start, output_shape=list(a.shape),
                          clusters=int(a.obs.leiden.nunique()))
        with rec.stage('figures_and_write'):
            figures(a, qc, out)
            a.write_h5ad(out/'analysis.h5ad', compression='gzip')
        rec.result['total_seconds'] = time.perf_counter()-start
        rec.finish(out/'benchmark.json')
        return a
    except Exception:
        rec.stop.set(); rec.thread.join()
        raise
