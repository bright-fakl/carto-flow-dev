"""``python make_figures.py run before.pkl`` on main, the same with ``after.pkl`` on the branch, then
``python make_figures.py draw before.pkl after.pkl``."""

import pickle
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
colors = {"Russia": "#17becf", "United States of America": "#2ca02c", "Canada": "#bcbd22", "Greenland": "#e377c2",
          "Australia": "#ff7f0e", "Brazil": "#9467bd", "India": "#d62728", "China": "#8c564b"}
RUNS = [("world", "sphere", 512), ("world", "plane", 512), ("us", "sphere", 256), ("us", "plane", 512)]


def frame(name, domain):
    gdf = load_world() if name == "world" else load_us_census()
    column = next(c for c in gdf.columns if "pop" in c.lower())
    if domain == "plane":
        gdf = gdf.to_crs("ESRI:54030" if name == "world" else 5070)
    return gdf, column


if sys.argv[1] == "run":
    out = {}
    for name, domain, grid in RUNS:
        gdf, column = frame(name, domain)
        options = MorphOptions(component_scaling="flow", grid=grid, n_iter=2000, show_progress=False)
        r = create_flow_cartogram(gdf, column, projection="sphere" if domain == "sphere" else None, options=options)
        label = f"{r.niterations} iterations, max error {r.get_errors().max_error_pct:.1f} %"
        out[name, domain] = (list(gdf.geometry), list(r.to_geodataframe().geometry), label)
        print(name, domain, grid, label)
    pickle.dump(out, open(sys.argv[2], "wb"))
else:
    before, after = (pickle.load(open(p, "rb")) for p in sys.argv[2:4])
    world = load_world()
    names = list(world[next(c for c in world.columns if c.lower() in ("name", "admin"))])
    fig, axes = plt.subplots(len(RUNS), 3, figsize=(21, 13), gridspec_kw=dict(height_ratios=[1, 1, 0.8, 0.8]))
    for row, (name, domain, grid) in enumerate(RUNS):
        input_ = before[name, domain][0]
        panels = [(f"input ({domain}, {grid} cells)", input_), ("main: " + before[name, domain][2], before[name, domain][1]),
                  ("this pull request: " + after[name, domain][2], after[name, domain][1])]
        for ax, (title, shapes) in zip(axes[row], panels):
            for i, geometry in enumerate(shapes):
                color = colors.get(names[i], "#ccc") if name == "world" else plt.cm.Pastel1(i % 9)
                for part in shapely.get_parts(geometry):
                    ax.fill(*part.exterior.xy, color=color, ec="#333", lw=0.3)
            ax.set_aspect("equal")
            ax.set_title(title, fontsize=11)
            ax.set_xticks([])
            ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(HERE / "maps.png", dpi=85)
