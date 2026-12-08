"""Size of holes and extra parts in the stored sweep runs."""
import sys

import numpy as np
import shapely

import lib2
from analyze2 import load

method, case = sys.argv[1], sys.argv[2]
R = load(method, case)
g0 = lib2.start_info(case)[0]
s = np.mean(shapely.area(g0))
big = []
for key, (m, w) in R.items():
    if w is None or not m["holes"]:
        continue
    g = shapely.from_wkb(w)
    u = shapely.union_all(g)
    hs = [shapely.Polygon(h).area / s for p in shapely.get_parts(u) for h in p.interiors]
    big.append((max(hs), key))
big.sort(reverse=True)
print(len(big), "runs with holes; largest hole (in mean areas):", big[:5])
u0 = shapely.union_all(g0)
print("input holes", [shapely.Polygon(h).area / s for p in shapely.get_parts(u0) for h in p.interiors])
