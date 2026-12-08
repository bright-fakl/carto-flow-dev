import sys

import numpy as np
import shapely

import draw
import lib2
import zengine

kw = eval("dict(" + sys.argv[1] + ")")
case = kw.pop("case", "sa")
g, dt, st = zengine.run_z(case, **kw)
g0 = lib2.start_info(case)[0]
nm = lib2.names(case)
for i, (a, b) in enumerate(zip(g0, g)):
    pa, pb = shapely.get_parts(a), shapely.get_parts(b)
    if len(pa) != len(pb):
        print(nm[i], len(pa), len(pb), sorted(shapely.area(pb) / shapely.area(b))[:3])
u = shapely.union_all(g)
for p in shapely.get_parts(u):
    for h in p.interiors:
        print("hole", shapely.Polygon(h).area / np.mean(shapely.area(g0)), h.centroid)
draw.grid(lib2.H + "/figs/t_parts.png", [("x", g)], case, w=6, h=8)
