"""World map: capped difference in the field, at a chosen grid. Arguments: grid cap tau sigma_km [n_iter]."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gfield, make_figures as M
from run_comb_lib import shapes

grid, cap, tau, sigma = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), 1000 * float(sys.argv[4])
n_iter = int(sys.argv[5]) if len(sys.argv) > 5 else 2000
C = next(iter(b.load("world")))
gfield.GRID, gfield.CAP = grid, cap or None
gfield.WIDTH, gfield.SIGMA, gfield.TAU, gfield.FIXED, gfield.OF_LAND, gfield.REFRESH = 1, sigma, tau, None, False, 10
out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=n_iter)
sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa")}
s, N = info["share"], C["names"]
print(f"grid {grid} cap {cap:g} tau {tau:g} sigma {sigma / 1000:.0f} km it {info['iterations']:4d} best {info['best_iteration']} conv {info['converged']} "
      f"max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} share mean {s.mean():.2f} "
      f"falklands {s[N.index('Falkland Is.')]:.2f} greenland {s[N.index('Greenland')]:.2f} antarctica {s[N.index('Antarctica')]:.2f} "
      f"{info['seconds']:.0f} s field {info['field_seconds']:.0f} s {sh}", flush=True)
pickle.dump((out, info), open(f"cap_world_{grid}_{cap:g}_{tau:g}_{sigma / 1000:.0f}.pkl", "wb"))
