""""flow" before and after other landmasses fade by the ratio of distances, for pull request 294.

Run ``python make_figures.py before`` on main, ``python make_figures.py after`` on the branch, then
``python make_figures.py draw``."""

import importlib.util
import pickle
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.flow_cartogram import MorphOptions, morph_geometries

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)
spec = importlib.util.spec_from_file_location("run", HERE.parent / "component-flow-enable-pr" / "run.py")
run = importlib.util.module_from_spec(spec)
spec.loader.exec_module(run)
CASES = (
    ("us", 256, "US states, 256"),
    ("world", 512, "world, 512"),
    ("world", 256, "world, 256"),
    ("seasia", 256, "South-East Asia, 256"),
    ("hawaii", 256, "Hawaii counties, 256"),
)


def morph(when):
    for case, grid, _ in CASES:
        g, v = run.load(case)
        options = MorphOptions(grid=grid, component_scaling="flow", show_progress=False, n_iter=2000)
        r = morph_geometries(g, v, options=options)
        e, out = r.get_errors(), list(r.get_geometry())
        note = f"{r.status.name.lower()}, max {e.max_error_pct:.3g}%, mean {e.mean_error_pct:.2g}%, "
        note += f"invalid {sum(not x.is_valid for x in out)}"
        pickle.dump((out, note), open(RESULTS / f"{case}_{grid}_{when}.pkl", "wb"))


def draw():
    fig, axes = plt.subplots(len(CASES), 3, figsize=(16, 3.6 * len(CASES)))
    for row, (case, grid, name) in zip(axes, CASES):
        panels = [(run.load(case)[0], f"{name}: input")]
        for when in ("before", "after"):
            out, note = pickle.load(open(RESULTS / f"{case}_{grid}_{when}.pkl", "rb"))
            panels.append((out, f"{when}: {note}"))
        for ax, (shapes, title) in zip(row, panels):
            for g in shapes:
                for part in shapely.get_parts(g):
                    ax.fill(*part.exterior.xy, "#cfd8e3", ec="#333", lw=0.3)
            ax.set_title(title, fontsize=9)
            ax.set_aspect("equal")
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(HERE / "flow.png", dpi=120)


draw() if sys.argv[1] == "draw" else morph(sys.argv[1])
