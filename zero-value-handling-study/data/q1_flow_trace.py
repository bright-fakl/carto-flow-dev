"""Q1: what happens to a zero-valued region of normal area in the flow cartogram.

Cases: 3 x 3 grid of unit squares (densified to 0.05) with the centre value 0, and the 49 contiguous US states
(carto_flow.data.load_us_census, Albers) with Wyoming or Texas set to 0.  Writes q1_flow_trace.json.

Run from a carto-flow checkout:
    PYTHONPATH=src NUMBA_NUM_THREADS=2 python q1_flow_trace.py
"""

import json
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import densify_coverage

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent


def trace(gdf, col, zi, **kw):
    opts = MorphOptions(show_progress=False, snapshot_every=1, save_internals=True, **kw)
    c = create_flow_cartogram(gdf, col, options=opts)
    grid = c.grid
    ints = {int(s.iteration): s for s in c.internals}
    rows = []
    for s in c.snapshots:
        a = shapely.area(np.asarray(s.geometry, dtype=object))
        row = dict(
            it=int(s.iteration),
            area=float(a[zi]),
            log_err=float(s.errors.log_errors[zi]),
            max_log=float(s.errors.max_log_error),
            mean_log=float(s.errors.mean_log_error),
        )
        # internals of the latest field recompute at or before this iteration
        k = max([i for i in ints if i <= s.iteration + 1], default=None)
        if k is not None and a[zi] > 0:
            ring = shapely.get_coordinates(s.geometry[zi])
            ix = np.clip(((ring[:, 0] - grid.xmin) / grid.dx).astype(int), 0, grid.sx - 1)
            iy = np.clip(((ring[:, 1] - grid.ymin) / grid.dy).astype(int), 0, grid.sy - 1)
            v = np.hypot(ints[k].vx, ints[k].vy)
            row["speed_boundary_over_max"] = float(v[iy, ix].mean() / v.max())
            row["rho_min_over_mean"] = float(ints[k].rho.min() / ints[k].rho.mean())
        rows.append(row)
    return dict(
        status=c.status.value,
        iterations=int(c.niterations),
        final_area=rows[-1]["area"],
        initial_area=rows[0]["area"],
        final_max_log=float(c.last.errors.max_log_error),
        final_mean_pct=float(c.last.errors.mean_error_pct),
        final_max_log_others=float(np.delete(np.abs(c.last.errors.log_errors), zi).max()),
        invalid=[int(i) for i in c.invalid_regions],
        cell_area=float(grid.dx * grid.dy),
        rows=rows,
    )


out = {}
geoms = [box(i, j, i + 1, j + 1) for j in range(3) for i in range(3)]
vals = [4.0] * 9
vals[4] = 0.0
g33 = densify_coverage(gpd.GeoDataFrame({"v": vals}, geometry=geoms), 0.05)
for grid in (64, 128, 256, 512):
    out[f"3x3_grid{grid}"] = trace(g33, "v", 4, grid=grid, n_iter=500)
out["3x3_grid256_n_iter100"] = trace(g33, "v", 4, grid=256, n_iter=100)
out["3x3_grid256_dt0.5"] = trace(g33, "v", 4, grid=256, dt=0.5)

S = data.load_us_census(population=True).reset_index(drop=True)
for state in ("Wyoming", "Texas"):
    zi = int(np.where(S["State Name"] == state)[0][0])
    g = S.copy()
    g["Population"] = g["Population"].astype(float)
    g.loc[zi, "Population"] = 0.0
    for tag, kw in (("n_iter500", dict(n_iter=500)), ("n_iter100", dict(n_iter=100)), ("dt0.5", dict(dt=0.5, n_iter=500))):
        out[f"{state}_{tag}"] = trace(g, "Population", zi, grid=256, **kw)
        r = out[f"{state}_{tag}"]
        print(state, tag, r["status"], r["iterations"], "area %.3g -> %.3g" % (r["initial_area"], r["final_area"]),
              "max_log %.2f" % r["final_max_log"], "others %.2f" % r["final_max_log_others"], r["invalid"], flush=True)
(HERE / "q1_flow_trace.json").write_text(json.dumps(out))
