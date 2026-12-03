import sys, warnings, pickle, numpy as np
sys.path.insert(0,'/home/fakl/carto-flow-dev/tile-layout-pr')
warnings.filterwarnings('ignore')
from scipy.spatial import cKDTree
import compare as C
import carto_flow
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram
from carto_flow.symbol_cartogram.layouts.tiles import _descent as D
V={'current':(0,2,9),'iso':(2,2,9),'cap4':(0,2,4),'linear':(0,1,3),'cap1':(0,1,1),'iso+cap4':(2,2,4),'iso+linear':(2,1,3),'iso+cap1':(2,1,1)}
data={k:C.load_case(k) for k in ('states','europe','africa')}
res={}
assert 'proto' in carto_flow.__file__
for name,(iso,pw,cap) in V.items():
    D._ISOLATED,D._GAP_POWER,D._HOP_CAP=float(iso),pw,float(cap)
    for k,d in data.items():
        g=C.unit_geometries(d); P=C.find_bordering_pairs(g)
        for c in (0.25,0.5,1.0):
            lr=create_symbol_cartogram(d['gdf'],layout=TileLayout(compactness=c),show_progress=False).layout_result; tr=lr.tiling_result
            t=cKDTree(np.asarray(tr.centers)).query(np.array([x.position for x in lr.transforms]))[1]
            u=np.full(len(tr.centers),-1); u[t]=np.arange(len(t)) if lr.source_indices is None else lr.source_indices
            m=C.metrics(u,tr,g,P); res[(name,k,c)]=(u,tr,g,d['labels'],m)
    ms=[res[(name,k,c)][4] for k in data for c in (0.25,0.5,1.0)]
    print(f"{name:11s} MEAN disp {np.mean([m['disp_mean'] for m in ms]):.3f} max {np.mean([m['disp_max'] for m in ms]):.2f} touch {np.mean([m['touch'] for m in ms]):.4f} false {np.mean([m['false'] for m in ms]):.1f} detached {sum(m['no_touch'] for m in ms)} pockets {np.mean([m['pockets'] for m in ms]):.2f}",flush=True)
    for k in data:
        print("   ",k,' | '.join(f"c={c}: {m['disp_mean']:.2f}/{m['disp_max']:.1f} t{m['touch']:.2f} f{m['false']} d{m['no_touch']}" for c in (0.25,0.5,1.0) for m in [res[(name,k,c)][4]]),flush=True)
pickle.dump(res,open(sys.argv[1],'wb'))
