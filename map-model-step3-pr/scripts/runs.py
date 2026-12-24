"""Run one version of the package on the inputs: python runs.py OUT_DIR NAME

NAME.pkl in OUT_DIR gets the outputs, errors and run information of every case.
"""

import pickle
import sys
import time
import warnings

import pandas as pd

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
out, name = sys.argv[1], sys.argv[2]
world, turned, states, triangle = (pd.read_pickle(f"{out}/{n}.pkl") for n in ("world", "turned", "states", "triangle"))

cases = {
    "states": (states, "Population", {}),
    "states, grid 1024": (states, "Population", {"grid": 1024}),
    "states, flow": (states, "Population", {"component_scaling": "flow"}),
    "world population": (world, "pop_est", {}),
    "world population, grid 512": (world, "pop_est", {"grid": 512}),
    "world population, flow": (world, "pop_est", {"component_scaling": "flow"}),
    "world population, prescale": (world, "pop_est", {"component_scaling": "prescale"}),
    "world GDP": (world, "gdp_md_est", {}),
    "turned world": (turned, "pop_est", {}),
    "turned world, flow": (turned, "pop_est", {"component_scaling": "flow"}),
    "triangle": (triangle, "value", {}),
}
create_flow_cartogram(states, "Population", projection="sphere", options=MorphOptions(show_progress=False))
result = {}
for label, (frame, column, options) in cases.items():
    seconds = []
    for _ in range(3):
        start = time.perf_counter()
        r = create_flow_cartogram(
            frame, column, projection="sphere", options=MorphOptions(show_progress=False, **options), validate=False
        )
        seconds.append(time.perf_counter() - start)
    e = r.get_errors()
    geometry = r.to_geodataframe().geometry
    result[label] = {
        "geometry": geometry,
        "status": r.status.value,
        "n": r.niterations,
        "mean": e.mean_error_pct,
        "max": e.max_error_pct,
        "invalid": int((~geometry.is_valid).sum()),
        "seconds": min(seconds),
    }
    print(label, {k: v for k, v in result[label].items() if k != "geometry"}, flush=True)
with open(f"{out}/{name}.pkl", "wb") as f:
    pickle.dump(result, f)
