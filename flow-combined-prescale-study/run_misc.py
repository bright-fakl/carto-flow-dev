"""A second pass on the flow results, density modifiers on the log input, and errors of the county runs."""

import pickle
import sys

import numpy as np
import shapely

import cases
import gcomp
from carto_flow.flow_cartogram import DensitySmooth
from carto_flow.flow_cartogram.density import compute_density_field_from_geometries as raster
from carto_flow.flow_cartogram.grid import Grid

if sys.argv[1] == "second":
    for case, path in (("world", "comp_world_flow_1024_deliv.pkl"), ("world", "comp_world_flow_512_deliv.pkl")):
        geoms, out = pickle.load(open(path, "rb"))[:2]
        arr = np.array(geoms, dtype=object)
        w = gcomp.block_width(arr, "region")
        a, region = gcomp.components(arr, w, 2.66 * w)
        fixed = shapely.make_valid(np.array(out, dtype=object))
        b, region_b = gcomp.components(fixed, gcomp.block_width(fixed, "region"), 2.66 * gcomp.block_width(fixed, "region"))
        pairs = lambda g, r: {frozenset((int(x), int(y))) for k in np.unique(g) for x in r[g == k] for y in r[g == k] if x < y}
        print(path, "components before", a.max() + 1, "after the first pass", b.max() + 1,
              "region pairs newly in one component", len(pairs(b, region_b) - pairs(a, region)), "no longer", len(pairs(a, region) - pairs(b, region_b)))
if sys.argv[1] == "mod":
    geoms, values, names = cases.load("world")
    arr = np.array(geoms, dtype=object)
    area = shapely.area(arr)
    target = values * area.sum() / values.sum()
    target = np.maximum(target, 1e-3 * target.mean())
    src = np.log(target / area)
    grid = Grid.from_bounds(tuple(shapely.total_bounds(arr)), size=256, margin=0.5, square=True)
    rho = raster(list(arr), src * area, grid, 0.0)
    out = DensitySmooth(sigma=3 * grid.dx)(rho.copy(), grid, None, 0.0)
    print(f"log input: mean {rho.mean():.3g}, |input| max {np.abs(rho).max():.3g}; after DensitySmooth max {np.abs(out).max():.3g} (factor {np.abs(out).max() / np.abs(rho).max():.3g})")
    shifted = DensitySmooth(sigma=3 * grid.dx)(1.0 + rho, grid, None, 1.0) - 1.0
    print(f"input shifted by the target density: after DensitySmooth max {np.abs(shifted).max():.3g}, mean {shifted.mean():.3g}, shifted mean {1 + rho.mean():.3g}")
if sys.argv[1] == "counties":
    values = cases.load("counties")[1]
    for label in sys.argv[2:]:
        geoms, out, names, row = pickle.load(open(f"comp_counties_{label}.pkl", "rb"))
        a, b = shapely.area(np.array(geoms, dtype=object)), shapely.area(np.array(out, dtype=object))
        target = values * a.sum() / values.sum()
        target = np.maximum(target, 1e-3 * target.mean())
        err = np.abs(np.log2(np.maximum(b, 1e-3 * target.mean()) / target))
        print(label, row["status"], row["it"], "regions over 10%:", int((err > np.log2(1.1)).sum()), "of", len(a),
              "median error %.1f%%" % (100 * (2 ** np.median(err) - 1)), "invalid", row["invalid"], "seconds", row["seconds"])
