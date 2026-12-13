"""Flat world map, log input. Arguments: by_polygon(0/1) reach_km (0: no riding along)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gstep, make_figures as M
from run_comb_lib import shapes
from run_strength import report

by_polygon, reach = bool(int(sys.argv[1])), float(sys.argv[2])
gstep.METHOD = "cut"
C = next(iter(b.load("world")))
cart, info = gstep.morph(list(C["geoms"]), C["values"], C["comps"], source="log", by_polygon=by_polygon, follow=reach * 1e3 or None, grid=1024, n_iter=2000)
out = list(cart.get_geometry())
info.update(iterations=cart.last.iteration, max_err=cart.get_errors().max_error_pct, converged=str(cart.status).split(".")[-1])
label = f"poly {int(by_polygon)} reach {reach:.0f}"
report(label, C, out, info)
N = C["names"]
moved = {}
for n in ("South Africa", "Mozambique", "Madagascar"):
    p, q = (max(shapely.get_parts(shapely.make_valid(g[N.index(n)])), key=lambda x: x.area).centroid for g in (C["geoms"], out))
    moved[n] = (round((q.x - p.x) / 1e3), round((q.y - p.y) / 1e3))
print(label, "groups", info["groups"], "moved", moved, f"seconds {info['seconds']:.0f}", flush=True)
pickle.dump((out, info), open(f"flat_{int(by_polygon)}_{reach:.0f}.pkl", "wb"))
