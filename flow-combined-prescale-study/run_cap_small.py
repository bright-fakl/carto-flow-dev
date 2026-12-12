"""Synthetic cases and the US with the capped difference. Argument: grid."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, gfield, make_figures as M
from run_comb_lib import shapes
gfield.GRID = int(sys.argv[1])
res = {}
for C in b.load("syn0,syn1,syn2,syn3,us"):
    sigmas = (200e3, 600e3) if C["case"] == "us" else (0.5, 2)
    for sigma in sigmas:
        for cap in (None, 1):
            gfield.WIDTH, gfield.SIGMA, gfield.TAU, gfield.FIXED, gfield.REFRESH, gfield.OF_LAND, gfield.CAP = 1, sigma, 0.5, None, 10, False, cap
            out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
            print(f"grid {gfield.GRID} {C['case']:5s} sigma {sigma:<8g} cap {cap or 0} it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"invalid {sum(not x.is_valid for x in out)} share {info['share'].mean():.2f} {shapes(C, out).get('Alaska', '') if C['shapes'] else shapes(C, out)}", flush=True)
            res[C["case"], sigma, cap] = out
            pickle.dump(res, open(f"cap_small_{gfield.GRID}.pkl", "wb"))
