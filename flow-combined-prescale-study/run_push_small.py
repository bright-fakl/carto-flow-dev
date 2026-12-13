"""Small cases with and without the push apart: B (share 0) and A (full)."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, gfield, matched, make_figures as M
from run_comb_lib import shapes
res = {}
gfield.GRID = matched.GRID = 1024
gfield.FIXED, gfield.WIDTH, gfield.REFRESH, matched.SCALE, matched.SUM = 0.0, 1, 0, 1, False
for C in b.load("syn0,syn1,syn2,syn3,us"):
    for name, mod, width in (("A", matched, 6 if C["case"] == "syn2" else 1), ("B", gfield, 1)):
        for push in (False, True):
            mod.WIDTH = width
            out, info = mod.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, push=push)
            sh = shapes(C, out)
            print(f"{C['case']:5s} {name}{' push' if push else '     '} width x{width} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"invalid {sum(not x.is_valid for x in out)} {({'Alaska': sh['Alaska']} if 'Alaska' in sh else sh)}", flush=True)
            res[C["case"], name, push] = out
            pickle.dump(res, open("push_small.pkl", "wb"))
