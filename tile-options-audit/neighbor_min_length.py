import sys, warnings, numpy as np, shapely
warnings.simplefilter("ignore")
sys.path.insert(0,"/home/fakl/carto-flow-dev/tile-quality"); sys.argv=["x","--none"]
import harness as H
from carto_flow.geo_utils.adjacency import find_adjacent_pairs, find_bordering_pairs
for name in ["states","europe","africa","asia","s-america","n-america","cd:Illinois"]:
    d=H.load(name); g=d["gdf"]; geoms=list(shapely.make_valid(np.asarray(list(g.geometry),dtype=object)))
    ts=2*np.sqrt(np.mean(shapely.area(np.asarray(geoms,dtype=object)))/np.pi)
    a={(i,j) for i,j,_ in find_adjacent_pairs(geoms)}
    b={(i,j) for i,j,_ in find_bordering_pairs(geoms)}
    out=[f"{name:12s} default {len(a)} bordering {len(b)}"]
    for f in (0.02,0.05,0.1):
        c={(i,j) for i,j,_ in find_adjacent_pairs(geoms,min_shared_length=f*ts)}
        out.append(f"minlen {f}: {len(c)} (only-generic {len(c-b)}, only-bordering {len(b-c)})")
    print(" | ".join(out))
