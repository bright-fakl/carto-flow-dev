import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from shapely.geometry import box
import synthetic as Sy
import prescale_flow as O
import fixed_rigid as F
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

def combs(gap):
    """Two combs whose teeth have the same gap to the other comb on both sides."""
    lower = shapely.union_all([box(0, 0, 10, 1)] + [box(2*k, 1, 2*k + 1 - gap, 6) for k in range(5)])
    upper = shapely.union_all([box(0, 7, 10, 8)] + [box(2*k + 1, 1 + gap, 2*k + 2 - gap, 7) for k in range(5)])
    geoms = [lower, upper, box(-16, -16, -10, -10), box(18, 16, 24, 22)]
    v = np.array([3.0 * lower.area, 0.3 * upper.area, 0, 0])
    rest = lower.area + upper.area - v[:2].sum()
    v[2:] = [36 + rest / 2, 36 + rest / 2]
    return [shapely.segmentize(g, 0.05) for g in geoms], v

res = {}
for gap in (0.1, 0.03, 0.02, 0.01, 0.003):
    g, v = combs(gap)
    comps = Sy.compute_connected_components(g)[1]
    spacing = 0.02 * np.sqrt(sum(x.area for x in g)) / 8
    for label, mod in (("current", O), ("fixed", F)):
        try:
            r = mod.flow_prescale(g, v, comps)
        except RuntimeError as e:
            print(f"gap {gap} (spacing {spacing:.3f}, {len(comps)} groups) {label}: FAILED: {e}"); res[gap, label] = None; continue
        td = v.sum() / sum(x.area for x in g)
        c = morph_geometries(r.geometries, v, target_density=td, options=MorphOptions(show_progress=False))
        end = list(c.get_geometry())
        k = [next(i for i, idx in enumerate(comps) if j in idx) for j in (0, 1)]
        print(f"gap {gap} {label}: overlap after pre {100*Sy.overlap(r.geometries):.3g}%, end {100*Sy.overlap(end):.3g}%, "
              f"length scale lower {r.scale[k[0]]:.2f} (target {r.target_scale[k[0]]:.2f}), upper {r.scale[k[1]]:.2f} (target {r.target_scale[k[1]]:.2f}), morph {c.niterations} it, max err {c.get_errors().max_error_pct:.3g}%")
        res[gap, label] = (r.geometries, end)
    res[gap, "input"] = g
pickle.dump(res, open("combs.pkl", "wb"))
