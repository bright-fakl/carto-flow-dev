"""Pre-scaling with the polygon rule against today's (whole regions), then the library's morph.
Arguments: case grid."""

import json
import pickle
import sys
import time

import numpy as np
import shapely

import cases
import gcomp
import make_figures as M
from carto_flow.flow_cartogram import MorphOptions, morph_geometries
from carto_flow.geo_utils.prescale import compute_connected_components, prescale_connected_components

case, grid = sys.argv[1], int(sys.argv[2])
geoms, values, names = cases.load(case)
arr = np.array(geoms, dtype=object)
density = values.sum() / shapely.area(arr).sum()
_, whole = compute_connected_components(geoms)
parts, region = shapely.get_parts(arr, return_index=True)
width = gcomp.block_width(arr, "region")
group_of, _ = gcomp.components(arr, width, 2.66 * width)
share = values[region] * shapely.area(parts) / shapely.area(arr)[region]
scaled = np.array(
    prescale_connected_components(
        list(parts), share, density, components=[list(np.flatnonzero(group_of == k)) for k in range(group_of.max() + 1)]
    ),
    dtype=object,
)
by_polygon = [shapely.multipolygons(scaled[region == r]) if (region == r).sum() > 1 else scaled[region == r][0] for r in range(len(arr))]
keep = {}
for label, pre in (("whole regions", list(prescale_connected_components(geoms, values, density, components=whole))), ("polygons", by_polygon)):
    t = time.perf_counter()
    ov = 100 * M.overlap(pre)[0]
    t = time.perf_counter() - t
    cart = morph_geometries(pre, values, target_density=density, options=MorphOptions(show_progress=False, grid=grid, n_iter=2000))
    out = list(cart.get_geometry())
    row = dict(overlap_after_prescale_pct=round(ov, 2), overlap_check_s=round(t, 2), status=cart.status.name.lower(), it=cart.niterations,
               max_err=float(f"{cart.get_errors().max_error_pct:.3g}"), invalid=sum(not g.is_valid for g in out),
               shape={n: cases.score(geoms[names.index(n)], out[names.index(n)]) for n in cases.WATCH[case]})
    print(case, grid, label, json.dumps(row), flush=True)
    keep[label] = (pre, out, row)
pickle.dump((geoms, keep, names), open(f"prescale_{case}_{grid}.pkl", "wb"))
