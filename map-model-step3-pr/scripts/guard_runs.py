"""Area-follow guard: runs whose outlines fold over, without the stall rule. Run with the package on the path."""

import sys
import time
import warnings
from collections import Counter

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")


def run(label, frame, column, **options):
    start = time.perf_counter()
    try:
        r = create_flow_cartogram(
            frame, column, projection="sphere", options=MorphOptions(show_progress=False, **options), validate=False
        )
        e = r.get_errors()
        out = r.to_geodataframe()
        text = (
            f"{r.status.value} n={r.niterations} best={r.best_iteration} mean {e.mean_error_pct:.2f} "
            f"max {e.max_error_pct:.1f} invalid {int((~out.is_valid).sum())}"
        )
    except Exception as error:
        text = f"RAISED {type(error).__name__}: {str(error)[:90]}"
    print(label, options, text, f"{time.perf_counter() - start:.1f}s", flush=True)


W = load_world()
w = W[(W.pop_est > 0) & (W.continent != "Seven seas (open ocean)") & (W.gdp_md_est > 0)].reset_index(drop=True)
part = sys.argv[1:] or ["blocks", "random", "gdp"]
if "blocks" in part:
    blocks = [box(lon, 65, lon + 10, 75) for lon in (0, 10, 20, 30)]
    g = gpd.GeoDataFrame({"v": [1.0, 1e5, 1, 1]}, geometry=shapely.segmentize(blocks, 1.0), crs=4326)
    run("blocks", g, "v", grid=32)
    run("blocks", g, "v", grid=32, stall_patience=None, n_iter=5000)
if "random" in part:
    count = Counter()
    start = time.perf_counter()
    for seed in range(24):
        frame = w.assign(v=np.random.default_rng(seed).lognormal(0, 2.5, len(w)))
        try:
            r = create_flow_cartogram(
                frame, "v", projection="sphere", options=MorphOptions(show_progress=False, grid=64), validate=False
            )
            count[r.status.value] += 1
            count["negative area"] += int((r.to_geodataframe().area < 0).any())
        except Exception as error:
            count[f"RAISED {str(error)[:60]}"] += 1
    print("24 random worlds", dict(count), f"{time.perf_counter() - start:.0f}s", flush=True)
if "gdp" in part:
    for grid in (64, 128, 256):
        for scaling in (None, "flow"):
            options = {"grid": grid, "stall_patience": None, "n_iter": 3000}
            if scaling:
                options["component_scaling"] = scaling
            run("world gdp", w, "gdp_md_est", **options)
