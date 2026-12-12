"""Figures: results drawn by their own plot methods. Before: projection=None draws the input coordinates (longitude and
latitude), as the previous branch did for these results; after: the default equal-area view."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import compact_coverage
from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.proportional_cartogram import partition_geometries, plot_partitions

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
world = load_world()
europe = world[(world.continent == "Europe") & (world.name != "Russia")].copy()
# France without French Guiana, which would stretch the view across the Atlantic
france = europe.name == "France"
europe.loc[france, "geometry"] = europe[france].geometry.clip_by_rect(-10, 35, 15, 55)

flow = create_flow_cartogram(world, "pop_est", options=MorphOptions(show_progress=False))
rows = {
    "Flow cartogram, whole earth": lambda ax, **k: flow.plot(ax=ax, legend=False, **k),
    "Noncontiguous, Europe": lambda ax, c=create_noncontiguous_cartogram(europe, "pop_est"), **k: c.plot(ax=ax, **k),
    "Partitions, Europe": lambda ax, c=partition_geometries(europe.assign(share=0.4), "share"), **k: plot_partitions(
        c, ax=ax, legend=False, **k
    ),
    "Compaction, Europe": lambda ax, c=compact_coverage(europe, 0.5), **k: c.plot(ax=ax, edgecolor="#333333", **k),
}
fig, axes = plt.subplots(len(rows), 2, figsize=(13, 20))
for row, (name, plot) in enumerate(rows.items()):
    for column, (label, kwargs) in enumerate([("longitude and latitude (projection=None)", {"projection": None}), ("default", {})]):
        ax = axes[row, column]
        plot(ax, **kwargs)
        ax.set_title(f"{name}: {label}", fontsize=11)
        ax.set_axis_off()
fig.tight_layout()
fig.savefig(HERE / "fig_plots.png", dpi=80)
plt.close(fig)

# The whole-earth flow cartogram, in which regions have moved across the poles: before, the plot converted the plane of
# the sphere vertex by vertex (as the animations still do); after, plot() cuts the regions at longitude 180.
import geopandas as gpd

fig, axes = plt.subplots(1, 2, figsize=(18, 5.5))
for ax, keep, label in zip(axes, [True, False], ["before: vertex by vertex", "after: cut at longitude 180, as plot() draws"]):
    geometries = flow._view_geometries(flow._computed_geometry(), "auto", keep_vertices=keep)
    frame = gpd.GeoDataFrame(geometry=list(geometries), crs=8857)
    frame.plot(ax=ax, color="#9ecae1", edgecolor="#333333", linewidth=0.3)
    ax.set_title(f"World by population, sphere, Equal Earth, {label}", fontsize=11)
    ax.set_axis_off()
    ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(HERE / "fig_poles.png", dpi=90)
