import sys, pickle, time
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, bench as b
from combined import combined_morph
from run_comb_lib import shapes
from carto_flow.flow_cartogram import MorphOptions, morph_geometries
C = b.load("world")[0]
g, v, comps = list(C["geoms"]), C["values"], C["comps"]
L = np.sqrt(sum(x.area for x in g)); dg = [shapely.segmentize(x, 0.0025 * L) for x in g]; td = v.sum() / sum(x.area for x in dg)
res = {}
def report(label, out, secs, extra):
    ov = M.overlap(out)
    print(f"{label:34s} {secs:6.1f} s  {extra}  overlap {100*ov[0]:.3g}% ({ov[1]})  invalid {sum(not x.is_valid for x in out)}\n      IoU {shapes(C, out)}", flush=True)
    res[label] = out; pickle.dump(res, open("more.pkl", "wb"))
for ell, n in ((0.02, 500), (0.02, 1500)):
    out, info = combined_morph(g, v, comps, ell=ell, n_iter=n)
    report(f"combined {ell}, {n} it", out, info["seconds"], f"it {info['iterations']} best {info['best_iteration']} group steps {info['group_steps']} max {info['max_err']:.3g} mean {info['mean_err']:.3g}")
    if n == 500:
        t0 = time.perf_counter()
        c = morph_geometries(out, v, target_density=td, options=MorphOptions(show_progress=False))
        e = c.get_errors()
        report("combined 0.02, then library morph", list(c.get_geometry()), time.perf_counter() - t0, f"it {c.niterations} {c.status.name} max {e.max_error_pct:.3g} mean {e.mean_error_pct:.3g}")
