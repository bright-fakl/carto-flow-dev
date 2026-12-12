import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import synthetic as Sy
from trace_blend import blend_prescale
t, g, v = Sy.cases()[2]
comps = Sy.compute_connected_components(g)[1]
k = [next(i for i, c in enumerate(comps) if j in c) for j in (0, 1)]
L_ = np.sqrt(sum(x.area for x in g))
res = {}
for ell in (0.01, 0.002, 0.04):
    for push in (False, True):
        info = {}
        out, ratio, _ = blend_prescale(g, v, comps, ell=ell, push=push, cut=30, unique=True, n_steps=30, info=info)
        L, o, gs = info["frame"]
        snaps = {}
        for step, e, drift, ar, X in info["log"]:
            if step in (4, 9, 19, 29):
                geo = shapely.set_coordinates(np.array(gs, dtype=object).copy(), X)
                snaps[step] = [shapely.affinity.affine_transform(x, [L, 0, 0, L, *o]) for x in geo]
        res[ell, push] = snaps
        print(f"ell {ell} ({ell*L_:.3f}) push {push}: area/target end {np.round(ratio[k], 2)}")
        for step, e, drift, ar, X in info["log"]:
            if step % 4 == 0 or step == 29:
                print(f"   step {step:2d} length factor this step lower {e[k[0]]:.3f} upper {e[k[1]]:.3f}; push speed lower {np.hypot(*drift[k[0]])*L:.2f} upper {np.hypot(*drift[k[1]])*L:.2f} (map units per unit time); area/target before step {np.round(ar[k], 2)}")
pickle.dump(res, open("trace.pkl", "wb"))
