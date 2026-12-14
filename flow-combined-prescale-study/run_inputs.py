"""The solver input of the component modes: log, as planned, against the ratio form, which for one component is the
library's own density.

    uv run python run_inputs.py grid case [case ...]

Fit with reach 0.163, blend width from the total land area, at least 1.5 cells; on the county sets and island groups of
run_counties.py, on "world" and on "us". Writes inputs_<case>_<grid>.png and .pkl.
"""

import pickle
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

import cases
import gcomp
import run_counties
from run_delivered import FIT, draw, note

warnings.filterwarnings("ignore")
VARIANTS = {"plain": dict(off=True), "fit, log input": FIT, "fit, ratio input": dict(FIT, inputs="ratio")}

if __name__ == "__main__":
    grid = int(sys.argv[1])
    for case in sys.argv[2:]:
        geoms, values, names = cases.load(case) if case in ("world", "us") else run_counties.load(case)
        keep = {"input": dict(out=geoms)}
        for label, kw in VARIANTS.items():
            cart, info = gcomp.morph(geoms, values, grid=grid, n_iter=2000, **kw)
            out = list(cart.get_geometry())
            errors = cart.get_errors()
            scores = np.array([cases.score(a, b) for a, b in zip(geoms, out)])
            r = dict(status=cart.status.name.lower(), max=float(errors.max_error_pct),
                     invalid=sum(not g.is_valid for g in out), shape=float(scores.mean()), poor=int((scores < 0.4).sum()))
            print(f"{case} {grid} {label:18s} {note(r)}, {cart.niterations} it, below 0.4: {r['poor']}, {info['seconds']:.0f} s", flush=True)
            keep[label] = dict(r, out=out)
        pickle.dump(keep, open(f"inputs_{case}_{grid}.pkl", "wb"))
        xmin, ymin, xmax, ymax = shapely.total_bounds(np.array(geoms, dtype=object))
        aspect = min(max((ymax - ymin) / (xmax - xmin), 0.45), 1.6)
        fig, axes = plt.subplots(1, 4, figsize=(24, 6 * aspect + 0.6), constrained_layout=True)
        for ax, (label, r) in zip(axes, keep.items()):
            draw(ax, r["out"], label if label == "input" else f"{label}: {note(r)}")
        fig.suptitle(f"{case}, {grid} cells")
        fig.savefig(f"inputs_{case}_{grid}.png", dpi=90)
