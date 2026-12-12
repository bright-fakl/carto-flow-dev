import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, bench as b, gauss
from run_comb_lib import shapes
res = {}
for C in b.load(sys.argv[1]):
    g, v, comps = list(C["geoms"]), C["values"], C["comps"]
    L = np.sqrt(sum(x.area for x in g)); dg = [shapely.segmentize(x, 0.0025 * L) for x in g]
    for width, tau in ((1.0, None), (2.0, None), (1.0, 0.25), (2.0, 0.25)):
        gauss.WIDTH = width
        label = f"width x{width:g}" + (f", turned down" if tau else "")
        try:
            out, info = gauss.combined_morph(g, v, comps, ell=0.02, every=3, tau=tau, n_iter=700)
        except Exception as ex:
            print(C["case"], label, "FAILED", type(ex).__name__, flush=True); continue
        ov = M.overlap(out)
        sh = shapes(C, out) if C["shapes"] else {}
        print(f"{C['case']:6s} {label:26s} {info['seconds']:5.1f} s it {info['iterations']} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100*ov[0]:.2g}% invalid {sum(not x.is_valid for x in out)}", flush=True)
        if sh: print("      IoU", {k: sh[k] for k in list(sh)[:8] if k[:5] in ("Antar","Green","Japan","Taiwa","Alask")}, flush=True)
        res[C["case"], label] = out
        pickle.dump(res, open("gauss.pkl", "wb"))
