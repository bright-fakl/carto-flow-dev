"""The component flow with the library's step rule. Arguments: case (us, world) source (off, ratio, log)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gstep, make_figures as M
from run_comb_lib import shapes
from run_strength import report

case, source = sys.argv[1], sys.argv[2]
C = next(iter(b.load(case)))
cart, info = gstep.morph(list(C["geoms"]), C["values"], C["comps"], source=source, grid=1024, n_iter=int(sys.argv[3]) if len(sys.argv) > 3 else 2000)
out = list(cart.get_geometry())
err = cart.get_errors()
info.update(status=str(cart.status).split(".")[-1], iterations=cart.last.iteration, max_err=err.max_error_pct,
            converged=str(cart.status).endswith("CONVERGED"))
label = f"{case} {source}"
if case == "world":
    report(label, C, out, info)
else:
    print(f"{label:12s} it {info['iterations']:4d} max {info['max_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} alaska {shapes(C, out).get('Alaska')}", flush=True)
print(f"{label} status {info['status']} seconds {info['seconds']:.0f} of which scaling field {info['field_seconds']:.0f}", flush=True)
pickle.dump((out, info), open(f"gstep_{case}_{source}.pkl", "wb"))
