"""The components' size changes and the worst regions of a pickled run. Arguments: pickle files."""

import pickle
import sys

import numpy as np
import shapely

import cases
import gcomp

case = sys.argv[1]
geoms, values, names = cases.load(case)
arr = np.array(geoms, dtype=object)
group_of, region = gcomp.components(arr, gcomp.block_width(arr, "region"), 2.66 * gcomp.block_width(arr, "region"))
part = shapely.area(shapely.get_parts(arr))
area = shapely.area(arr)
target = values * area.sum() / values.sum()
floored = np.maximum(target, 1e-3 * target.mean())
A = np.bincount(group_of, weights=part)
At = np.bincount(group_of, weights=part / area[region] * floored[region])
change = np.log(At / A)
print("components with |log size change| > 2:")
for k in np.flatnonzero(np.abs(change) > 2):
    who = sorted({str(names[r]) for r in region[group_of == k]})
    print(f"  {change[k]:6.1f} area {A[k] / 1e9:8.0f}e3 km2 {who[:3]}{' ...' if len(who) > 3 else ''}")
for path in sys.argv[2:]:
    out = pickle.load(open(path, "rb"))[1]
    a = shapely.area(np.array(out, dtype=object))
    ratio = np.maximum(a, 1e-3 * floored.mean()) / floored
    err = np.where(ratio >= 1, ratio - 1, 1 / ratio - 1) * 100
    worst = np.argsort(-err)[:6]
    print(path, "regions over 10%:", int((err > 10).sum()), "worst:", [(str(names[i]), round(float(err[i])), f"{target[i] / 1e9:.1f}e3 km2 target") for i in worst])
