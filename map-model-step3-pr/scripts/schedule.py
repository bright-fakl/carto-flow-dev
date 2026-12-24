"""The component-flow runs with the velocity field recomputed on a fixed schedule (recompute_on_rise=None), and the
first iteration at which the error curves of two runs differ. Run with the package of main and of the branch.
"""

import warnings

import numpy as np

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
W = load_world()
world = W[W.pop_est > 0].reset_index(drop=True)
for label, frame, column in (
    ("states", load_us_census(population=True), "Population"),
    ("world", world, "pop_est"),
):
    for rise in (0.01, None):
        r = create_flow_cartogram(
            frame,
            column,
            projection="sphere",
            options=MorphOptions(show_progress=False, component_scaling="flow", recompute_on_rise=rise),
        )
        e = r.get_errors()
        curve = r.convergence.mean_errors_pct
        print(
            f"{label} recompute_on_rise={rise} {r.status.value} n={r.niterations} mean {e.mean_error_pct:.3f} "
            f"max {e.max_error_pct:.1f}; mean error at 50, 100: {curve[50]:.3f}, {curve[100]:.3f}",
            flush=True,
        )
