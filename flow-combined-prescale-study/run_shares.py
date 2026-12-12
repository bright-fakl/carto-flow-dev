"""Each group's size change split between scaling and the morph, by how much its neighbors interact with it."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np
import bench as b, shares, make_figures as M
from run_comb_lib import shapes
res = {}
VARIANTS = (("scaling only (B)", None, False), ("fields differ, 0.25", 0.25, False), ("fields differ, 0.5", 0.5, False),
            ("fields differ, 1", 1.0, False), ("nearness, 0.25", 0.25, True), ("nearness, 1", 1.0, True))
for C in b.load(sys.argv[1]):
    widths = (1, 6) if C["case"].startswith("syn") else (1,)
    for width in widths:
        for label, tau, prox in VARIANTS:
            shares.WIDTH, shares.SCALE, shares.PROX = width, 1, prox
            try:
                out, info = shares.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=2000, tau=tau)
            except Exception as ex:
                print(C["case"], label, "FAILED", type(ex).__name__, ex, flush=True); continue
            sh = {k[:6]: s for k, s in shapes(C, out).items() if k[:5] in ("Antar", "Green", "Alask", "Russi", "Canad", "Japan", "Taiwa")} if C["shapes"] else ""
            beta = 1 - info["alpha"]
            print(f"{C['case']:5s} x{width} {label:20s} it {info['iterations']:4d} conv {info['converged']} max {info['max_err']:.3g} mean {info['mean_err']:.3g} "
                  f"overlap {100 * M.overlap(out)[0]:.2g}% invalid {sum(not x.is_valid for x in out)} beta mean {beta.mean():.2f} max {beta.max():.2f} {info['seconds']:.0f} s {sh}", flush=True)
            res[C["case"], width, label] = out
            pickle.dump(res, open(f"shares_{sys.argv[1].replace(',', '_')}.pkl", "wb"))
