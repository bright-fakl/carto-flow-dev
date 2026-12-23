import sys, json, time, numpy as np, shapely
from lib import *

name, grid, cs, variant = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
w = world()
opts = dict(grid=grid, component_scaling=None if cs == "none" else cs, stall_patience=None, n_iter=5000)
kw = {}
if variant == "dt4":
    opts.update(dt=0.05, n_iter=20000)
    kw["every"] = 400
if variant.startswith("dense"):
    w.geometry = shapely.segmentize(w.geometry.values, float(variant[5:]))
if variant == "neutral":
    kw["neutral"] = True
if variant == "floor":  # raise every target to the area of one grid cell
    v = w.v.to_numpy(float)
    cell = 1.0 / (grid * grid // 2)
    for _ in range(20):
        v = np.maximum(v, cell * v.sum())
    w["v"] = v
if variant.startswith("adapt"):
    from adapt import Adapt
    Adapt(float(variant[5:])).install()
if variant == "recompute1":
    opts["recompute_every"] = 1
t = time.time()
r, rec = run(w, Probe(**kw), **opts)
rec.update(name=name, grid=grid, cs=cs, variant=variant, seconds=time.time() - t)
json.dump(rec, open(sys.argv[5], "w"))
print(name, grid, cs, variant, {k: rec.get(k) for k in ("raised_at", "status", "best", "mean_pct", "first")}, "%.0fs" % rec["seconds"])
