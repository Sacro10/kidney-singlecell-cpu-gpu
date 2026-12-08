import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import scanpy as sc

MARKERS = {'Proximal tubule':['Lrp2','Slc34a1'], 'Loop of Henle':['Umod','Slc12a1'],
           'Distal tubule':['Slc12a3'], 'Collecting duct':['Aqp2','Atp6v1b1'],
           'Podocyte':['Nphs1','Nphs2'], 'Endothelium':['Pecam1','Kdr'],
           'Immune':['Ptprc','Cd3d','Lyz2']}

def save(fig, out, name):
    for suffix in ['png','pdf']:
        fig.savefig(Path(out)/f'{name}.{suffix}', dpi=300, bbox_inches='tight')
    plt.close(fig)

def figures(a, qc, out):
    plt.rcParams.update({'font.size':10, 'pdf.fonttype':42, 'axes.spines.top':False, 'axes.spines.right':False})
    fig, axes = plt.subplots(1,3,figsize=(10,3))
    for ax, col, label in zip(axes, ['total_counts','n_genes_by_counts','pct_counts_mt'], ['Counts / cell','Genes / cell','Mitochondrial counts (%)']):
        ax.hist(qc[col], bins=40, color='#287d8e'); ax.set_xlabel(label); ax.set_ylabel('Cells')
    save(fig,out,'qc')
    fig, ax = plt.subplots(figsize=(6,5))
    sc.pl.umap(a, color='leiden', title='Mouse kidney • Leiden clusters', ax=ax, show=False, frameon=False)
    save(fig,out,'umap_clusters')
    markers = {k:[g for g in v if g in a.raw.var_names] for k,v in MARKERS.items()}
    markers = {k:v for k,v in markers.items() if v}
    if markers:
        dp = sc.pl.dotplot(a, markers, groupby='leiden', use_raw=True, return_fig=True,
                          title='Candidate lineage markers • log-normalized counts')
        dp.make_figure(); save(dp.fig,out,'marker_dotplot')
        genes = [g for group in markers.values() for g in group][:6]
        sc.pl.umap(a, color=genes, use_raw=True, ncols=3, show=False, color_map='viridis')
        save(plt.gcf(),out,'umap_markers')
    fig, ax = plt.subplots(figsize=(5,3))
    ax.plot(np.arange(1,len(a.uns['pca']['variance_ratio'])+1),a.uns['pca']['variance_ratio'],'o-',ms=3)
    ax.set(xlabel='Principal component',ylabel='Explained variance fraction')
    save(fig,out,'pca_variance')

def benchmark_chart(paths, output):
    records = [json.loads(Path(p).read_text()) for p in paths]
    if not records or any(r.get('status') != 'complete' for r in records):
        raise ValueError('Only completed measured runs can be plotted')
    if len({(r['input_sha256'],json.dumps(r['parameters'],sort_keys=True)) for r in records}) != 1:
        raise ValueError('Different inputs or parameters cannot share a benchmark chart')
    stages = list(dict.fromkeys(s for r in records for s in r['stages_seconds']))
    fig, ax = plt.subplots(figsize=(10,5))
    width = .8 / len(records); x = np.arange(len(stages))
    for i,r in enumerate(records):
        vals=[r['stages_seconds'].get(s,np.nan) for s in stages]
        ax.bar(x+i*width, vals, width, label=f"{r['backend']} run {i+1}")
    ax.set_xticks(x+width*(len(records)-1)/2, stages, rotation=50, ha='right')
    ax.set_ylabel('Measured wall time (seconds)'); ax.legend()
    ax.set_title('Measured stages • first-use work included where incurred • no inferred speedup')
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    fig.tight_layout(); fig.savefig(output,dpi=300,bbox_inches='tight'); plt.close(fig)
