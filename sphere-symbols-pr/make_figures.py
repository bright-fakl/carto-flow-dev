"""Figures of the report. Run from a carto-flow checkout: uv run python make_figures.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world()
views = [(20, 10), (90, 25), (180, 0), (-90, 20), (0, 75), (0, -60)]
sphere = create_symbol_cartogram(world, "pop_est", layout="sphere", show_progress=False)

fig, axes = plt.subplots(2, 3, figsize=(16, 11))
for ax, view in zip(axes.flat, views, strict=True):
    plot_globe(sphere, "pop_est", view=view, ax=ax, legend=False)
    ax.set_title(f"view={view}")
fig.tight_layout()
fig.savefig(OUT / "fig_sphere.png", dpi=75)

# before: the packing layout in a flat equal-area projection of the whole earth
flat = create_symbol_cartogram(world.to_crs(equal_area_crs()), "pop_est", show_progress=False)
fig, axes = plt.subplots(1, 3, figsize=(18, 6), width_ratios=[1.6, 1, 1])
flat.symbols.plot(ax=axes[0], color="#44709d")
xmin, ymin, xmax, ymax = world.to_crs(equal_area_crs()).total_bounds
axes[0].plot([xmin, xmax, xmax, xmin, xmin], [ymin, ymin, ymax, ymax, ymin], color="black", linewidth=1)
axes[0].set_title('before: "packing" in equal_area_crs(); the rectangle is the map of the earth')
axes[0].set_aspect("equal")
axes[0].set_axis_off()
for ax, view in zip(axes[1:], [(90, 25), (0, 70)], strict=True):
    plot_globe(sphere, "pop_est", view=view, ax=ax, legend=False)
    ax.set_title(f'after: layout="sphere", view={view}')
fig.tight_layout()
fig.savefig(OUT / "fig_before_after.png", dpi=75)
