"""World map at a chosen grid without the field: morph only, scaling within groups (share 0), both at full strength.
Arguments: variant (morph, share0, full) grid."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfield, matched, make_figures as M
from run_comb_lib import shapes

variant, grid = sys.argv[1], int(sys.argv[2])
C = next(iter(b.load("world")))
g, v, comps = list(C["geoms"]), C["values"], C["comps"]
if variant == "share0":
    gfield.GRID, gfield.FIXED, gfield.WIDTH, gfield.REFRESH = grid, 0.0, 1, 0
    out, info = gfield.combined_morph(g, v, comps, ell=0.02, every=3, n_iter=2000)
else:
    matched.GRID, matched.WIDTH, matched.SCALE, matched.SUM = grid, 1, 0 if variant == "morph" else 1, False
    out, info = matched.combined_morph(g, v, comps, ell=0.02, every=3, n_iter=2000)
sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa")}
print(f"{variant:6s} grid {grid} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} "
      f"overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} {info['seconds']:.0f} s {sh}", flush=True)
pickle.dump((out, info), open(f"grid_base_{variant}_{grid}.pkl", "wb"))
