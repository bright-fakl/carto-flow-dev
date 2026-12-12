import sys, time, pickle
sys.path.insert(0, "../flow-prescale-study")
import numpy as np
import make_figures as M
import prescale_flow as P
from scipy.spatial import cKDTree
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

class NoCheck:
    def __init__(s, x): s.t = cKDTree(x)
    def query(s, x, **k):
        if "distance_upper_bound" in k:  # the nearest-other-coast search
            return np.full(len(x), np.inf), np.zeros(len(x), dtype=int)
        return s.t.query(x, **k)

res = {}
for case in ("us", "world"):
    C = M.load_case(case)
    g, v, comps = C["geoms"], C["values"], C["comps"]
    td = v.sum() / sum(x.area for x in g)
    morph_geometries(g, v, target_density=td, options=MorphOptions(show_progress=False, n_iter=10))
    for label, tree in (("with check", cKDTree), ("no check", NoCheck)):
        P.cKDTree = tree
        r = P.flow_prescale(g, v, comps)
        ov = M.overlap(r.geometries)
        print(f"{case} {label}: pre {r.seconds:.2f} s, max constraints {r.n_constraints_max}, overlap after pre {100*ov[0]:.3g}% ({ov[1]} pairs)", flush=True)
        t0 = time.perf_counter()
        c = morph_geometries(r.geometries, v, target_density=td, options=MorphOptions(show_progress=False))
        out = list(c.get_geometry()); e = c.get_errors(); ovm = M.overlap(out)
        print(f"   morph {time.perf_counter()-t0:.2f} s, {c.niterations} it {c.status.name}, overlap at end {100*ovm[0]:.3g}% ({ovm[1]} pairs), errors mean {e.mean_error_pct:.3g} max {e.max_error_pct:.3g}", flush=True)
        res[case, label] = (r.geometries, out, ov, ovm)
pickle.dump(res, open(sys.argv[1], "wb"))

import synthetic as Sy
for title, g, v in Sy.cases():
    _, comps = Sy.compute_connected_components(g)
    td = v.sum() / sum(x.area for x in g)
    for label, tree in (("with check", cKDTree), ("no check", NoCheck)):
        P.cKDTree = tree
        r = P.flow_prescale(g, v, comps)
        c = morph_geometries(r.geometries, v, target_density=td, options=MorphOptions(show_progress=False))
        print(f"{title} | {label}: overlap after pre {100*Sy.overlap(r.geometries):.3g}%, at end {100*Sy.overlap(list(c.get_geometry())):.3g}%, max err {c.get_errors().max_error_pct:.3g}, {c.niterations} it", flush=True)
        res[title, label] = (r.geometries, list(c.get_geometry()))
pickle.dump(res, open(sys.argv[1], "wb"))
