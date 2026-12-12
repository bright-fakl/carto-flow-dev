"""Share of each group's size change left to the morph, from a fixed spatial field of neighbor dissimilarity."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np
import bench as b, field, make_figures as M
from run_comb_lib import shapes
res = {}
for C in b.load(sys.argv[1]):
    variants = [(f"field, tau {t}", t, None) for t in (0.5, 2, 5)]
    if C["case"] == "us":
        variants += [(f"fixed {f}", 1, f) for f in (0, 0.5, 1)]
    for label, tau, fixed in variants:
        field.TAU, field.FIXED, field.WIDTH = tau, fixed, 1
        out, info = field.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
        sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa", "main ")} if C["shapes"] else ""
        s = info["share"]
        print(f"{C['case']:5s} {label:14s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100 * M.overlap(out)[0]:.2g}% "
              f"invalid {sum(not x.is_valid for x in out)} share mean {s.mean():.2f} {info['seconds']:.0f} s {sh}", flush=True)
        res[C["case"], label] = out
        pickle.dump(res, open(f"field_{sys.argv[1].replace(',', '_')}.pkl", "wb"))
