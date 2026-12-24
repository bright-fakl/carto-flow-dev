"""One ingredient at a time: python ablate.py CASE VARIANT [VARIANT ...], with the package of main or of the branch.

Variants of the input:
  none      as given
  seg:D     points added every D degrees along the straight lines in longitude and latitude (the reading of main)
  noise:A   every value times 1 + A times a normal random number (seed after a second colon)
  common:F+A:SEED  common:F with noise
  common:F  the input read by the branch and written to the pickle F (--write F), so that both versions get the same
            points along the shortest paths
"""

import sys
import warnings

import numpy as np
import pandas as pd
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
W = load_world()
w = W[(W.pop_est > 0) & (W.gdp_md_est > 0)].reset_index(drop=True)
CASES = {
    "gdp-long": (
        w[w.continent != "Seven seas (open ocean)"].reset_index(drop=True),
        "gdp_md_est",
        {"stall_patience": None, "n_iter": 3000},
    ),
    "states-flow": (load_us_census(population=True), "Population", {"component_scaling": "flow"}),
    "world-flow": (W[W.pop_est > 0].reset_index(drop=True), "pop_est", {"component_scaling": "flow"}),
}


def variant(frame, column, text):
    kind, _, argument = text.partition(":")
    if kind == "seg":
        lonlat = frame.to_crs(4326)
        return lonlat.set_geometry(shapely.segmentize(lonlat.geometry.values, float(argument)), crs=4326)
    if kind == "noise":
        amplitude, _, seed = argument.partition(":")
        factor = 1.0 + float(amplitude) * np.random.default_rng(int(seed or 1)).standard_normal(len(frame))
        return frame.assign(**{column: frame[column].astype(float) * factor})
    if kind == "common":
        path, _, noise = argument.partition("+")
        common = pd.read_pickle(path)
        return variant(common, column, "noise:" + noise) if noise else common
    return frame


case = sys.argv[1]
frame, column, options = CASES[case]
if sys.argv[2] == "--write":
    from carto_flow.geo_utils.plane import from_plane, to_plane

    plane = to_plane(frame)
    geometry = shapely.make_valid(from_plane(plane.geometry.values, shortest=True))
    frame.to_crs(4326).set_geometry(geometry, crs=4326).to_pickle(sys.argv[3])
    sys.exit()
for text in sys.argv[2:]:
    r = create_flow_cartogram(
        variant(frame, column, text),
        column,
        projection="sphere",
        options=MorphOptions(show_progress=False, **options),
        validate=False,
    )
    e = r.get_errors()
    print(
        f"{case} {text.rsplit('/', 1)[-1]:14s} {r.status.value} n={r.niterations} best={r.best_iteration} "
        f"mean {e.mean_error_pct:.3f} max {e.max_error_pct:.1f}",
        flush=True,
    )
