"""Figures of the report: run with carto-flow on the path, from the branch fix/view-edge-cut."""

import warnings

warnings.filterwarnings("ignore")

import matplotlib.pyplot as plt
import pyproj

from carto_flow.data import load_world
from carto_flow.geo_utils import view
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.symbol_cartogram import create_symbol_cartogram

world = load_world()
world = world[world.name != "Antarctica"].reset_index(drop=True)
packing = create_symbol_cartogram(world, "pop_est", layout="packing", projection="sphere")
tiles = create_symbol_cartogram(world, "pop_est", layout="tiles", projection="sphere")
scaled = create_noncontiguous_cartogram(world, "pop_est", projection="sphere")

cut = view._cut_at_edge  # without it, view_geometries converts as on main


def figure(name, plot, centers):
    fig, axes = plt.subplots(len(centers), 3, figsize=(18, 3.4 * len(centers)), squeeze=False)
    for row, lon_0 in zip(axes, centers):
        projection = f"+proj=eqearth +lon_0={lon_0}"
        view._cut_at_edge = cut
        outlines = view.view_frame(world, pyproj.CRS(projection))
        outlines.plot(ax=row[0], facecolor="#e8e8e8", edgecolor="#666666", linewidth=0.3)
        row[0].set_title(f"input outlines, lon_0={lon_0}")
        for ax, label, function in ((row[1], "before", lambda series, _: series), (row[2], "after", cut)):
            view._cut_at_edge = function
            plot(ax, projection)
            ax.set_title(f"{label}, lon_0={lon_0}")
        for ax in row:
            ax.set_aspect("equal")
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(name, dpi=90)
    plt.close(fig)


figure("fig_symbols.png", lambda ax, p: packing.plot(ax=ax, projection=p), (150, -90))
figure("fig_tiling.png", lambda ax, p: tiles.plot_tiling(ax=ax, projection=p), (150, -90))
figure("fig_noncontiguous.png", lambda ax, p: scaled.plot(ax=ax, projection=p, legend=False), (150, -90))
