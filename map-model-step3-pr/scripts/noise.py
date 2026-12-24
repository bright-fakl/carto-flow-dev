"""Spread of the errors under tiny changes of the values: python noise.py CASE [SEEDS]

Seed 0 is the unchanged input; every other seed multiplies each value by 1 + 1e-9 times a normal random number. Run it
with the package of main and with that of the branch.
"""

import sys
import warnings

import numpy as np

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
W = load_world()
w = W[(W.pop_est > 0) & (W.gdp_md_est > 0)].reset_index(drop=True)
land = w[w.continent != "Seven seas (open ocean)"].reset_index(drop=True)
CASES = {
    "gdp-long": (land, "gdp_md_est", {"stall_patience": None, "n_iter": 3000}),
    "states-flow": (load_us_census(population=True), "Population", {"component_scaling": "flow"}),
    "world-flow": (W[W.pop_est > 0].reset_index(drop=True), "pop_est", {"component_scaling": "flow"}),
}
case = sys.argv[1]
seeds = int(sys.argv[2]) if len(sys.argv) > 2 else 12
frame, column, options = CASES[case]
means, maxima = [], []
for seed in range(seeds):
    factor = 1.0 + (1e-9 * np.random.default_rng(seed).standard_normal(len(frame)) if seed else 0.0)
    r = create_flow_cartogram(
        frame.assign(v=frame[column].astype(float) * factor),
        "v",
        projection="sphere",
        options=MorphOptions(show_progress=False, **options),
        validate=False,
    )
    e = r.get_errors()
    means.append(e.mean_error_pct)
    maxima.append(e.max_error_pct)
    print(f"{case} seed {seed} {r.status.value} n={r.niterations} best={r.best_iteration} mean {e.mean_error_pct:.3f} max {e.max_error_pct:.1f}", flush=True)
for name, x in (("mean", means), ("max", maxima)):
    print(f"{case} {name}: min {min(x):.3f} median {np.median(x):.3f} max {max(x):.3f}")
