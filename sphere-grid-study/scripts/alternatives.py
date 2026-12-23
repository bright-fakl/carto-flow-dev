"""Cheaper changes to the longitude-latitude grid, run as morphs of the world with the current code, and the share of
the component scaling's distance search that falls near the poles.

Usage: python alternatives.py OUT.json
"""

import json
import sys
import time
import warnings

import numpy as np

import carto_flow.data as data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram, sphere_component_flow
from carto_flow.geo_utils.plane import RADIUS

warnings.filterwarnings("ignore")
world = data.load_world()


def run(grid, scaling):
    options = MorphOptions(show_progress=False, grid=grid, component_scaling=scaling)
    return create_flow_cartogram(world, "pop_est", options=options, projection="sphere")


for scaling in (None, "flow"):
    run(64, scaling)  # compile

# window cells of the distance search by latitude
window = sphere_component_flow._window
counts = {"cells": 0, "beyond_60": 0, "full_circle": 0}


def counted(a, b, angle, nx, ny):
    j0, j1, first, count, wrap = window(a, b, angle, nx, ny)
    lat = -90 + (np.arange(j0, j1) + 0.5) * 180 / ny
    counts["cells"] += (j1 - j0) * count
    counts["beyond_60"] += int((np.abs(lat) > 60).sum()) * count
    counts["full_circle"] += (j1 - j0) * count if count >= nx else 0
    return j0, j1, first, count, wrap


sphere_component_flow._window = counted
run((256, 128), "flow")
sphere_component_flow._window = window
shares = {k: counts[k] / counts["cells"] for k in ("beyond_60", "full_circle")}
print(shares)

rows = []
for scaling in (None, "flow"):
    for grid in ((256, 128), (256, 96), (256, 80), (192, 96), (512, 256)):
        times = []
        for _ in range(2):
            start = time.perf_counter()
            out = run(grid, scaling)
            times.append(time.perf_counter() - start)
        errors = out.get_errors()
        rows.append({"scaling": scaling, "grid": f"{grid[0]}x{grid[1]}", "seconds": min(times),
                     "iterations": out.niterations, "status": str(out.status).split(".")[-1],
                     "mean_error_pct": errors.mean_error_pct, "max_error_pct": errors.max_error_pct,
                     "within_10pct": float(np.mean(np.abs(2 ** np.abs(errors.log_errors) - 1) < 0.1))})  # fmt: skip
        print(json.dumps(rows[-1]), flush=True)
json.dump({"window_shares": shares, "runs": rows}, open(sys.argv[1], "w"), indent=1)
