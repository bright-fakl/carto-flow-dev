import sys, warnings, numpy as np, shapely
warnings.simplefilter("ignore")
sys.path.insert(0,"/home/fakl/carto-flow-dev/tile-quality"); sys.argv=["x","--none"]
import harness as H
from carto_flow.geo_utils.adjacency import find_adjacent_pairs, find_bordering_pairs
for name in ["states","europe","africa","asia","s-america","n-america","cd:Illinois"]:
    d=H.load(name); g=d["gdf"]; geoms=list(shapely.make_valid(np.asarray(list(g.geometry),dtype=object)))
    a={(i,j) for i,j,_ in find_adjacent_pairs(geoms)}; b={(i,j) for i,j,_ in find_bordering_pairs(geoms)}
    lab=g["name"] if "name" in g else (g["State Name"] if "State Name" in g else None)
    nm=(lambda p: f"{lab.iloc[p[0]]}-{lab.iloc[p[1]]}") if lab is not None else str
    print(f"{name:12s} generic {len(a)} bordering {len(b)} both {len(a&b)} generic-only {len(a-b)} bordering-only {len(b-a)}")
    for lbl,s in (("  generic only",a-b),("  bordering only",b-a)):
        if s: print(lbl,[nm(p) for p in sorted(s)][:8])
