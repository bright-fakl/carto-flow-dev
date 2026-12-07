import sys, warnings, numpy as np, shapely
warnings.simplefilter("ignore")
sys.path.insert(0,"/home/fakl/carto-flow-dev/tile-quality"); sys.argv=["x","--none"]
import harness as H
from carto_flow.geo_utils.adjacency import find_adjacent_pairs, find_bordering_pairs
for name in ["states","europe","africa","asia","s-america","n-america","cd:Illinois"]:
    d=H.load(name); g=d["gdf"]; geoms=list(shapely.make_valid(np.asarray(list(g.geometry),dtype=object)))
    a={(i,j) for i,j,_ in find_adjacent_pairs(geoms)}
    out=[f"{name:12s} generic {len(a)}"]
    for bf,mf in ((0.001,0.001),(0.002,0.002),(0.005,0.001),(0.01,0.001)):
        c={(i,j) for i,j,_ in find_bordering_pairs(geoms,buffer_fraction=bf,min_length_fraction=mf)}
        out.append(f"bf{bf} mf{mf}: {len(c)} (g-only {len(a-c)}, b-only {len(c-a)})")
    print(" | ".join(out))
