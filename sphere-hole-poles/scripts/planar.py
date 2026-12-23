"""Planar flow morph on the same data (equal-area projection), for comparison: folds, slivers, errors by iteration."""
import sys, json, numpy as np, shapely
from lib import *

nx, cs, n_iter = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
w = world()
r = create_flow_cartogram(w, "v", projection="EPSG:8857", options=MorphOptions(
    grid=nx, component_scaling=None if cs == "none" else cs, stall_patience=None, n_iter=n_iter,
    snapshot_every=100, show_progress=False, validity=sys.argv[5] if len(sys.argv) > 5 else "check"))


def parts(geoms):
    return shapely.get_parts(np.asarray(list(geoms), dtype=object))


start = shapely.is_ccw(shapely.get_exterior_ring(parts(w.to_crs("EPSG:8857").geometry)))
series = []
for s in r.snapshots.snapshots:
    if s.geometry is None:
        continue
    g = np.asarray(list(s.geometry), dtype=object)
    p = parts(g)
    q = 4 * np.pi * shapely.area(p) / shapely.length(shapely.get_exterior_ring(p)) ** 2
    ccw = shapely.is_ccw(shapely.get_exterior_ring(p))
    series.append({"it": s.iteration, "invalid_regions": int((~shapely.is_valid(g)).sum()),
                   "reversed_rings": int((ccw != start).sum()) if len(ccw) == len(start) else None,
                   "thin_rings": int((q < THIN).sum()), "mean_pct": s.errors.mean_error_pct,
                   "max_pct": s.errors.max_error_pct})
e = r.get_errors()
json.dump({"nx": nx, "cs": cs, "best": r.snapshots.best_iteration, "mean_pct": e.mean_error_pct,
           "max_pct": e.max_error_pct, "series": series}, open(sys.argv[4], "w"))
print(nx, cs, n_iter, r.status.value, "best", r.snapshots.best_iteration, "mean %.1f max %.0f" % (e.mean_error_pct, e.max_error_pct))
for s in series[:: max(len(series) // 8, 1)]:
    print("  ", {k: (round(v, 1) if isinstance(v, float) else v) for k, v in s.items()})
