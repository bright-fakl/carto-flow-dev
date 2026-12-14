import warnings, sys
import numpy as np, shapely, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
from carto_flow.data import load_world, load_us_census
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
colors = {"Russia": "#17becf", "United States of America": "#2ca02c", "Canada": "#bcbd22", "Greenland": "#e377c2",
          "Australia": "#ff7f0e", "Brazil": "#9467bd", "India": "#d62728", "China": "#8c564b"}
world = load_world()
names = list(world[next(c for c in world.columns if c.lower() in ("name", "admin"))])
col = next(c for c in world.columns if "pop" in c.lower())
runs = [("input", None)]
for grid in (256, 512):
    for scaling in ("none", "flow"):
        r = create_flow_cartogram(world, col, projection="sphere", options=MorphOptions(component_scaling=scaling, grid=grid, n_iter=2000, show_progress=False))
        e = r.get_errors()
        out = r.to_geodataframe()
        inv = int((~out.geometry.is_valid).sum())
        runs.append((f"{'plain' if scaling == 'none' else 'flow'}, {grid} cells\n{r.status.name.lower()} after {r.niterations}, max error {e.max_error_pct:.1f} %", out))
        print("F", grid, scaling, r.status.name, r.niterations, round(e.max_error_pct, 2), round(e.mean_log_error, 4), inv, flush=True)
fig, axes = plt.subplots(len(runs), 2, figsize=(18, 4.6 * len(runs)), gridspec_kw=dict(width_ratios=[3, 2]))
for row, (title, gdf) in enumerate(runs):
    geoms = list(world.geometry if gdf is None else gdf.geometry)
    for ax, extent in zip(axes[row], ((-180, 180, -90, 90), (-20, 150, -45, 75))):
        for name, g in zip(names, geoms):
            for part in shapely.get_parts(g):
                xy = shapely.get_coordinates(part.exterior)
                for turn in (-360, 0, 360):
                    ax.fill(xy[:, 0] + turn, xy[:, 1], color=colors.get(name, "#ccc"), ec="#333", lw=0.3)
        ax.set_xlim(extent[:2]); ax.set_ylim(extent[2:]); ax.set_aspect("equal"); ax.set_title(title, fontsize=11)
fig.tight_layout()
fig.savefig(sys.argv[1] + "/world.png", dpi=80)
