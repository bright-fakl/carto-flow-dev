import sys, json, numpy as np, shapely
from lib import *
from adapt import Adapt

grid, variant, out = int(sys.argv[1]), sys.argv[2], sys.argv[3]
w = world()
rings = sr.SphereRings(list(to_plane(w).geometry))
land = rings.compute_areas().sum() / sr._SPHERE
cells = {"floor1": 1, "floor4": 4, "floor4adapt": 4}.get(variant)
if cells:  # raise every target to the area of *cells* grid cells
    v = w.v.to_numpy(float)
    share = cells / (grid * grid // 2) / land
    for _ in range(50):
        v = np.maximum(v, share * v.sum())
    w["v"] = v
if "adapt" in variant:
    Adapt(0.5).install()
n = 5000
p = Probe(every=500, overlap=True)
r, rec = run(w, p, grid=grid, stall_patience=None, n_iter=n)
if r is not None:
    h = r.convergence
    rec["history"] = [(int(h.iterations[i]), float(h.mean_errors_pct[i])) for i in range(49, len(h.iterations), 50)]
json.dump(rec, open(out, "w"))
print(grid, variant, rec.get("raised_at"), rec.get("best"), rec.get("mean_pct"))
for s in p.series[1::2]:
    print("   it %d invalid %d reversed %d thin %d overlap %.2f edge %.1f" % (s["it"], s["invalid_regions"], s["reversed_rings"], s["thin_rings"], s["overlap_pct"], s["longest_edge_deg"]))
if r is not None:
    print("   mean error", [(i, round(e, 1)) for i, e in rec["history"][9::10]], flush=True)
