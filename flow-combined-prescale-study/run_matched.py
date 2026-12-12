"""Morph field and Gaussian-localized scaling fields in the same unit (log area ratio), simply combined."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import make_figures as M, bench as b, matched
from run_comb_lib import shapes
res = {}
widths = [int(x) for x in sys.argv[2].split(",")]
for C in b.load(sys.argv[1]):
    g, v, comps = list(C["geoms"]), C["values"], C["comps"]
    L = np.sqrt(sum(x.area for x in g)); dg = [shapely.segmentize(x, 0.0025 * L) for x in g]
    for label, scale, summed, width in [("morph only", 0, False, 1)] + [(f"{'sum' if s else 'average'} x{w}", 1, s, w) for s in (False, True) for w in widths]:
        matched.WIDTH, matched.SUM, matched.SCALE = width, summed, scale
        try:
            out, info = matched.combined_morph(g, v, comps, ell=0.02, every=3, n_iter=700)
        except Exception as ex:
            print(C["case"], label, "FAILED", type(ex).__name__, ex, flush=True); continue
        sh = shapes(C, out) if C["shapes"] else {}
        sh = {k: sh[k] for k in sh if k[:5] in ("Antar", "Green", "Japan", "Taiwa", "Alask")}
        print(f"{C['case']:6s} {label:12s} it {info['iterations']} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} overlap {100*M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} {sh}", flush=True)
        res[C["case"], label] = out
        pickle.dump(res, open(f"matched_{sys.argv[1].replace(',', '_')}.pkl", "wb"))
