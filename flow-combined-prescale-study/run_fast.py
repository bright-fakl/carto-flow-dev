"""Timing and results of the three ways to sum the scalings. Arguments: case source method check(0/1) [n_iter]."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfast, gstep, make_figures as M
from run_comb_lib import shapes
from run_strength import report

case, source, method, check = sys.argv[1:5]
gstep.METHOD, gstep.CHECK = method, bool(int(check))
C = next(iter(b.load(case)))
cart, info = gstep.morph(list(C["geoms"]), C["values"], C["comps"], source=source, grid=1024, n_iter=int(sys.argv[5]) if len(sys.argv) > 5 else 2000)
out = list(cart.get_geometry())
info.update(iterations=cart.last.iteration, max_err=cart.get_errors().max_error_pct, converged=str(cart.status).split(".")[-1])
label = f"{case} {source} {method}"
if case == "world":
    report(label, C, out, info)
else:
    print(f"{label:16s} it {info['iterations']:4d} max {info['max_err']:.3g} invalid {sum(not x.is_valid for x in out)} alaska {shapes(C, out).get('Alaska')}", flush=True)
print(f"{label} seconds {info['seconds']:.1f}, scaling field {info['field_seconds']:.1f}: " + ", ".join(f"{k} {v:.1f}" for k, v in gfast.TIMES.items()), flush=True)
pickle.dump((out, info), open(f"fast_{case}_{source}_{method}.pkl", "wb"))
