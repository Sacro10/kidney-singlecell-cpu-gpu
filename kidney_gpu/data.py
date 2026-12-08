"""Acquire an immutable Figshare release; never extract untrusted paths."""
import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile
import numpy as np
import pandas as pd
import scanpy as sc
from scipy import sparse

URL = "https://ndownloader.figshare.com/files/10700167"
MD5 = "54b906fda6d1deca563860de75412527"

def digest(path, algorithm="sha256"):
    h = hashlib.new(algorithm)
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def validate(a):
    x = a.X.data if sparse.issparse(a.X) else np.asarray(a.X).ravel()
    if not a.obs_names.is_unique or not a.var_names.is_unique:
        raise ValueError("Duplicate cell/gene identifiers")
    if not np.isfinite(x).all() or (x < 0).any() or not np.allclose(x, np.round(x)):
        raise ValueError("Expected finite nonnegative integer counts")
    if min(a.shape) < 3 or np.any(np.asarray(a.X.sum(axis=1)).ravel() == 0):
        raise ValueError("Empty cells or insufficient dimensions")

def acquire(root="data", cells=2000, seed=42):
    root = Path(root); root.mkdir(parents=True, exist_ok=True)
    out = root / f"kidney-{cells or 'all'}-seed{seed}.h5ad"
    if out.exists() and out.with_suffix(".json").exists():
        previous = json.loads(out.with_suffix(".json").read_text())
        if previous['h5ad_sha256'] != digest(out):
            raise ValueError("Prepared data checksum mismatch")
        validate(sc.read_h5ad(out))
        return out
    archive = root / "droplet.zip"
    if not archive.exists():
        temp = archive.with_suffix(".partial")
        urllib.request.urlretrieve(URL, temp)
        temp.replace(archive)
    if digest(archive, "md5") != MD5:
        raise ValueError("Archive checksum mismatch; remove data/droplet.zip and retry")
    archive_sha = digest(archive)
    with zipfile.ZipFile(archive) as z:
        members = [n for n in z.namelist() if "kidney" in n.lower() and n.endswith("/matrix.mtx") and not n.startswith("__MACOSX")]
        if not members:
            raise ValueError("Kidney matrices missing from pinned archive")
        matrices = []
        from scipy.io import mmread
        for member in sorted(members):
            prefix = member.rsplit("/", 1)[0]
            with z.open(member) as f:
                x = mmread(f).T.tocsr().astype(np.float32)
            with z.open(prefix + "/genes.tsv") as f:
                genes = pd.read_csv(f, sep="\t", header=None)
            with z.open(prefix + "/barcodes.tsv") as f:
                barcodes = pd.read_csv(f, sep="\t", header=None)[0]
            a = sc.AnnData(x)
            a.obs_names = [prefix.split("/")[-1] + ":" + b for b in barcodes]
            a.var_names = genes[1].astype(str)
            a.var_names_make_unique()
            a.obs["source_file"] = prefix
            matrices.append(a)
    import anndata as ad
    a = ad.concat(matrices, join="outer", merge="same") if len(matrices) > 1 else matrices[0]
    a.var_names_make_unique()
    validate(a)
    available = a.n_obs
    if cells and cells < available:
        ids = np.sort(np.random.default_rng(seed).choice(available, cells, replace=False))
        a = a[ids].copy()
    a.X = sparse.csr_matrix(a.X, dtype=np.float32)
    out = root / f"kidney-{cells or 'all'}-seed{seed}.h5ad"
    # Archive is reproducibly downloadable; release its disk space before writing.
    archive.unlink()
    a.write_h5ad(out, compression="gzip")
    validate(sc.read_h5ad(out))
    manifest = dict(url=URL, archive_md5=MD5, archive_sha256=archive_sha,
                    members=sorted(members), seed=seed, requested_cells=cells,
                    available_cells=available, shape=list(a.shape), h5ad_sha256=digest(out))
    out.with_suffix(".json").write_text(json.dumps(manifest, indent=2)+"\n")
    return out
