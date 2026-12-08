import json
import numpy as np
import pytest
import scanpy as sc
from scipy import sparse
from kidney_gpu.data import validate, digest
from kidney_gpu.benchmark import Recorder
from kidney_gpu.plots import benchmark_chart

def counts():
    a=sc.AnnData(sparse.csr_matrix(np.ones((40,50),dtype=np.float32)))
    return a

@pytest.mark.parametrize('bad',[-1,np.nan,.5,np.inf])
def test_reject_invalid_counts(bad):
    a=counts(); a.X[0,0]=bad
    with pytest.raises(ValueError): validate(a)

def test_zero_and_duplicate():
    a=counts(); a.X[0,:]=0
    with pytest.raises(ValueError): validate(a)
    a=counts(); a.obs_names=['same']*40
    with pytest.raises(ValueError): validate(a)

def test_valid_sparse_and_dense():
    a=counts(); validate(a); a.X=a.X.toarray(); validate(a)

def test_digest(tmp_path):
    p=tmp_path/'x'; p.write_text('abc')
    assert digest(p)=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'

def test_recorder_and_chart(tmp_path):
    r=Recorder('cpu')
    with r.stage('measured'): sum(range(100))
    r.result.update(input_sha256='example',parameters={})
    p=tmp_path/'run.json'; r.finish(p)
    d=json.loads(p.read_text())
    assert d['stages_seconds']['measured']>0
    assert d['hardware']['gpu'] is None
    benchmark_chart([p],tmp_path/'chart.png')
    assert (tmp_path/'chart.png').stat().st_size>0
    d['status']='pending'; p.write_text(json.dumps(d))
    with pytest.raises(ValueError): benchmark_chart([p],tmp_path/'bad.png')

def test_cpu_smoke(tmp_path):
    from kidney_gpu.pipeline import run
    rng=np.random.default_rng(42)
    rates=np.ones((64,400))*2
    rates[:32,:100]=20
    rates[32:,100:200]=20
    a=sc.AnnData(sparse.csr_matrix(rng.poisson(rates).astype(np.float32)))
    a.var_names=[f'Gene{i}' for i in range(a.n_vars)]
    p=tmp_path/'counts.h5ad'; a.write_h5ad(p)
    run(p,tmp_path/'run')
    out=sc.read_h5ad(tmp_path/'run/analysis.h5ad')
    assert out.n_obs==64
    assert np.isfinite(out.obsm['X_umap']).all()
    assert out.obsp['connectivities'].shape==(64,64)
    assert 'counts' in out.layers
    from kidney_gpu.compare import compare
    result=compare(tmp_path/'run/analysis.h5ad',tmp_path/'run/analysis.h5ad',tmp_path/'agreement.json')
    assert result['ari']==1
    assert result['pca_neighbor_overlap']==1

def test_offline_acquisition_and_cache(tmp_path, monkeypatch):
    import hashlib
    import io
    import zipfile
    from scipy.io import mmwrite
    import kidney_gpu.data as data
    archive=tmp_path/'droplet.zip'
    buf=io.BytesIO(); mmwrite(buf,sparse.coo_matrix(np.ones((8,10),dtype=np.float32)))
    with zipfile.ZipFile(archive,'w') as z:
        prefix='droplet/Kidney-fixture/'
        z.writestr(prefix+'matrix.mtx',buf.getvalue())
        z.writestr(prefix+'genes.tsv',''.join(f'id{i}\tGene{i}\n' for i in range(8)))
        z.writestr(prefix+'barcodes.tsv',''.join(f'cell{i}\n' for i in range(10)))
        z.writestr('../not-extracted','irrelevant')
    monkeypatch.setattr(data,'MD5',hashlib.md5(archive.read_bytes()).hexdigest())
    path=data.acquire(tmp_path,cells=5)
    a=sc.read_h5ad(path); assert a.shape==(5,8)
    assert not archive.exists()
    assert data.acquire(tmp_path,cells=5)==path
    with open(path,'ab') as f: f.write(b'corruption')
    with pytest.raises(ValueError,match='checksum'): data.acquire(tmp_path,cells=5)
