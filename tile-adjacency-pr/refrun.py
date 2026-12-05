"""Reference-map layouts without a matrix, with the binary and with the weighted matrix: python refrun.py <outdir>.

Scored with tile-single-assignment-pr/cmp_new.py (key "new", without its final dump), run from the sources of draft PR 210."""
import sys, pickle, warnings
import numpy as np
import common as K
from carto_flow.symbol_cartogram import create_symbol_cartogram, TileLayout
from carto_flow.symbol_cartogram.adjacency import compute_adjacency
from carto_flow.geo_utils.adjacency import find_bordering_pairs
import shapely
warnings.simplefilter("ignore")
for variant in ("none", "borders", "weighted"):
    out = {}
    for name in K.DEV + K.HOLDOUT:
        data = K.load(name)
        g = data["gdf"]; n = len(g)
        m = None
        if variant == "borders":
            m = np.zeros((n, n))
            for a, b, _ in find_bordering_pairs(list(shapely.make_valid(g.geometry.values))):
                m[a, b] = m[b, a] = 1
        elif variant == "weighted":
            m = compute_adjacency(g, mode="weighted")
        uog = np.asarray(data["unit_of_geom"])
        if not (uog == np.arange(n)).all():
            continue
        lr = create_symbol_cartogram(g, layout=TileLayout(), adjacency=m, show_progress=False).layout_result
        cen = np.array([t.position for t in lr.transforms])
        pos = np.empty((n, 2)); pos[lr.source_indices] = cen
        out[name] = dict(pos=pos)
    pickle.dump(out, open(f"{sys.argv[1]}/ref_{variant}.pkl", "wb"))
    print(variant, list(out), flush=True)
