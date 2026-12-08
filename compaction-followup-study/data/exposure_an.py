"""Analysis of the exposure sweeps (question 3).

usage: python exposure_an.py CASE [OPT]   (OPT: exposure or coast_floor)
Per coast weight and exposure e: compactness, pure tension energy (coast + borders, cost 1, over disk perimeters),
Pearson correlation of input and output coast share, number of regions with an input coast share above 5 % whose
output share is below 3 % (buried), the share of the region of interest, pair flips against the previous e, and the
mean / min IoU against the previous e.
"""

import pickle
import sys

import lib2
import numpy as np
import shapely
from brazil import per_region, tension

case = sys.argv[1]
opt = sys.argv[2] if len(sys.argv) > 2 else "exposure"
d = pickle.load(open(f"{lib2.H}/data/{opt}_{case}.pkl", "rb"))
g0 = lib2.start_info(case)[0]
f0 = per_region(g0, case)[0]
nm = lib2.names(case)
_, tol, _ = lib2.start_info(case)
for cw in sorted({k[0] for k in d}):
    es = sorted(e for c, e in d if c == cw)
    prev = None
    for e in es:
        m, w = d[(cw, e)]
        if w is None:
            print(cw, e, m)
            continue
        g = shapely.from_wkb(w)
        f = per_region(g, case)[0]
        buried = [nm[i] for i in range(len(g)) if f0[i] > 0.05 and f[i] < 0.03]
        r = np.corrcoef(f0, f)[0, 1]
        extra = ""
        if prev is not None:
            iou = lib2.compare(case, g, prev)
            fl = len(set(lib2.pair_lengths(g, tol)) ^ set(lib2.pair_lengths(prev, tol)))
            extra = f"vs previous e: flips {fl} IoU {iou[0]:.3f}/{iou[1]:.2f}"
        focus = f"Brazil {f[4]:.3f}" if case == "sa" else ""
        print(f"{case} cw {cw:4.0f} e {e:.2f} comp {m['comp']:.3f} tension {tension(g):.4f} lost {m['lost']} "
              f"r(coast in, out) {r:.2f} buried {buried} {focus} dev120 {m['int_dev']:.1f} err {m['err']:.0e} "
              f"holes {m['holes']} t {m['time']:.1f} {extra}", flush=True)
        prev = g
