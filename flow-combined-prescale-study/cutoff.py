import sys
sys.path.insert(0, "../flow-prescale-study")
import numpy as np, shapely
import make_figures as M
import prescale_flow as P
import synthetic as Sy
from scipy.spatial import cKDTree

def bounded(D):
    class B:
        def __init__(s, x): s.t = cKDTree(x)
        def query(s, x, **k):
            if "distance_upper_bound" in k: k["distance_upper_bound"] = D
            return s.t.query(x, **k)
    return B

cases = []
for name in ("us", "world"):
    C = M.load_case(name); cases.append((name, C["geoms"], C["values"], C["comps"]))
for t, g, v in Sy.cases():
    cases.append((t[:30], g, v, Sy.compute_connected_components(g)[1]))
for name, g, v, comps in cases:
    ref = None
    for label, D in (("unlimited", np.inf), ("cutoff 0.1", 0.1), ("cutoff 0.04", 0.04)):
        P.cKDTree = bounded(D)
        r = P.flow_prescale(g, v, comps)
        ov = M.overlap(r.geometries)
        ref = ref or r.geometries
        diff = sum(shapely.make_valid(a).symmetric_difference(shapely.make_valid(b)).area for a, b in zip(ref, r.geometries)) / sum(a.area for a in ref)
        print(f"{name} | {label}: {r.seconds:.2f} s, overlap {100*ov[0]:.3g}% ({ov[1]} pairs), substeps {r.n_substeps}, differs from unlimited {100*diff:.3g}%", flush=True)
