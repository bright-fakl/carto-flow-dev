"""World map: the filter-based field, blending at about 200 km."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np
import bench as b, gfield, make_figures as M
from run_comb_lib import shapes
C = next(iter(b.load("world")))
res = {}
gfield.REFRESH = 10
for sigma, tau in ((200e3, 0.25), (200e3, 0.5), (400e3, 0.5), (200e3, 2)):
    gfield.WIDTH, gfield.SIGMA, gfield.TAU, gfield.FIXED, gfield.OF_LAND = 1, sigma, tau, None, False
    out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
    sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa")}
    s, h = info["share"], np.array(info["hist"])
    over = int((np.abs(np.log2(shapely.area(out) / (C["values"] / (C["values"].sum() / sum(x.area for x in C["geoms"]))))) > np.log2(1.1)).sum()) if False else None
    print(f"sigma {sigma / 1000:.0f} km tau {tau} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
          f"invalid {sum(not x.is_valid for x in out)} share mean {s.mean():.2f} falklands {s[C['names'].index('Falkland Is.')]:.2f} greenland {s[C['names'].index('Greenland')]:.2f} antarctica {s[C['names'].index('Antarctica')]:.2f} {info['seconds']:.0f} s {sh}", flush=True)
    res[sigma, tau] = out
    pickle.dump(res, open("gfield_world_nbhd.pkl", "wb"))
