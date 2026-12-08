"""Which region has the worst IoU between a run and its neighbor run."""
import sys

import numpy as np
import shapely

import lib2
import sweep2
from analyze2 import load

method, case, par = sys.argv[1], sys.argv[2], sys.argv[3]
R = load(method, case)
nm = lib2.names(case)
g0 = lib2.start_info(case)[0]
vals, nf = sweep2.SWEEPS[par]
for v in vals:
    a, b = R[("sweep", par, v)], R[("neighbor", par, nf(v))]
    ga, gb = shapely.from_wkb(a[1]), shapely.from_wkb(b[1])
    iou = shapely.area(shapely.intersection(ga, gb)) / shapely.area(shapely.union(ga, gb))
    k = int(np.argmin(iou))
    print(v, nm[k], round(float(iou[k]), 3), "area/mean", round(float(shapely.area(g0[k]) / shapely.area(g0).mean()), 4),
          "parts", len(shapely.get_parts(g0[k])), len(shapely.get_parts(ga[k])))
