"""Each region scaled by its own factor about its group's center. Arguments: case morph(0/1)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfield_rates as gfield, make_figures as M
from run_comb_lib import shapes
from run_strength import report

case, with_morph = sys.argv[1], bool(int(sys.argv[2]))
C = next(iter(b.load(case)))
gfield.GRID, gfield.FIXED, gfield.WIDTH, gfield.REFRESH = 1024, 0.0, 1, 0
out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, push=True, internal=with_morph)
label = f"{case} {'with morph' if with_morph else 'scaling only'}"
if case == "world":
    report(label, C, out, info)
else:
    print(f"{label:22s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
          f"invalid {sum(not x.is_valid for x in out)} alaska {shapes(C, out).get('Alaska')}", flush=True)
pickle.dump((out, info), open(f"rates_{case}_{int(with_morph)}.pkl", "wb"))
