"""The same absolute drop-off widths (km) on the US and the world, matched units, averaged scaling."""
import sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np
import bench as b, matched, make_figures as M
from run_comb_lib import shapes
for name in ("us", "world"):
    C = next(iter(b.load(name)))
    L = np.sqrt(sum(x.area for x in C["geoms"]))
    for km in (25, 50, 100, 200, 400):
        matched.WIDTH, matched.SCALE = km * 1000 / (0.773 * 0.02 * L), 1
        out, info = matched.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
        sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Austr", "Alask", "Russi", "Canad", "Japan", "Taiwa")}
        print(f"{name:5s} {km:4d} km it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} {info['seconds']:.0f} s "
              f"overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} {sh}", flush=True)
