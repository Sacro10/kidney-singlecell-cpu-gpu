import json
from pathlib import Path
import numpy as np
import scanpy as sc
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.neighbors import NearestNeighbors

def compare(left, right, output):
    lpath,rpath=Path(left),Path(right)
    lm=json.loads((lpath.parent/'benchmark.json').read_text())
    rm=json.loads((rpath.parent/'benchmark.json').read_text())
    if lm['input_sha256'] != rm['input_sha256'] or lm['parameters'] != rm['parameters']:
        raise ValueError('Input/parameter mismatch')
    a,b=sc.read_h5ad(lpath),sc.read_h5ad(rpath)
    if not a.obs_names.equals(b.obs_names) or not a.var_names.equals(b.var_names):
        raise ValueError('Filtered cell/gene ordering or HVG selection differs; investigate before comparing')
    for obj in [a,b]:
        for key in ['X_pca','X_umap']:
            if not np.isfinite(obj.obsm[key]).all():
                raise ValueError('Nonfinite embedding')
        if obj.obsp['connectivities'].shape != (obj.n_obs,obj.n_obs):
            raise ValueError('Invalid graph shape')
    delta = (a.raw.X - b.raw.X).tocsr()
    max_delta = float(np.max(np.abs(delta.data))) if delta.nnz else 0.0
    if max_delta > 1e-4:
        raise ValueError('Normalized expression differs beyond tolerance')
    def nn(x):
        return NearestNeighbors(n_neighbors=16,algorithm='brute').fit(x).kneighbors(x,return_distance=False)[:,1:]
    na,nb=nn(a.obsm['X_pca']),nn(b.obsm['X_pca'])
    overlap=float(np.mean([len(set(x)&set(y))/15 for x,y in zip(na,nb)]))
    ari=float(adjusted_rand_score(a.obs.leiden,b.obs.leiden))
    nmi=float(normalized_mutual_info_score(a.obs.leiden,b.obs.leiden))
    def top(obj):
        if 'rank_genes_groups' not in obj.uns:
            return set()
        df=sc.get.rank_genes_groups_df(obj,group=None)
        if 'group' not in df:
            return set(df.head(10)['names'])
        return set(df.groupby('group',observed=True).head(10)['names'])
    ta,tb=top(a),top(b)
    result=dict(max_log_expression_absolute_difference=max_delta,cells=a.n_obs,genes=a.n_vars,ari=ari,nmi=nmi,pca_neighbor_overlap=overlap,
                top_marker_union_jaccard=(len(ta&tb)/len(ta|tb) if ta|tb else None),
                review_required=bool(ari<.5 or overlap<.5),
                note='ARI/overlap <0.5 triggers review, not a universal biological acceptance threshold; clusters need not match')
    Path(output).write_text(json.dumps(result,indent=2)+'\n')
    return result
