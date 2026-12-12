"""The filter-based field computed once against recomputed every 10 iterations."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import bench as b, gfield, make_figures as M
from run_comb_lib import shapes
res = {}
for C in b.load("syn0,syn1,syn2,syn3,us"):
    sigmas = (200e3, 600e3) if C["case"] == "us" else (0.25, 0.5, 2)
    for sigma in sigmas:
        for of_land in (False,):
            refresh, gfield.OF_LAND = 10, of_land
            gfield.WIDTH, gfield.SIGMA, gfield.TAU, gfield.FIXED, gfield.REFRESH = 1, sigma, 0.5, None, refresh
            out, info = gfield.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000)
            print(f"{C['case']:5s} sigma {sigma:<8g} neighborhood it {info['iterations']:4d} conv {info['converged']} overlap {100 * M.overlap(out)[0]:.2g}% "
                  f"invalid {sum(not x.is_valid for x in out)} share at end {info['share'].mean():.2f} field {1000 * info['field_seconds']:.0f} ms "
                  f"{shapes(C, out).get('Alaska', '') if C['shapes'] else ''}", flush=True)
            res[C["case"], sigma, refresh] = out
            pickle.dump(res, open("nbhd_small.pkl", "wb"))
