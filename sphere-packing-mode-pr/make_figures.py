"""World symbol cartograms by population: flat layout before, projection="sphere" after.

Writes fig_before_after.png and fig_centroid.png next to this file.
"""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world
from carto_flow.geo_utils import to_lonlat

HERE = Path(__file__).parent
VIEWS = [(20, 15), (100, 30), (-80, 0), (175, -20)]

world = load_world()
projected = world.to_crs("ESRI:54035")  # Equal Earth: what a flat computation of the whole earth uses


def symbols(gdf, **kwargs):
    return create_symbol_cartogram(gdf, "pop_est", show_progress=False, **kwargs)


def on_the_map(result):
    """The flat result in longitude and latitude, without the symbols that lie outside the map."""
    frame = result.to_geodataframe()
    inside = []
    for i in range(len(frame)):
        try:
            to_lonlat(frame.iloc[[i]])
            inside.append(i)
        except ValueError:
            pass
    print(f"{len(frame) - len(inside)} of {len(frame)} symbols lie outside the map")
    return frame.iloc[inside]


def figure(rows, path):
    fig, axes = plt.subplots(len(rows), len(VIEWS), figsize=(4 * len(VIEWS), 4.2 * len(rows)))
    for row, (name, result) in zip(axes, rows):
        for ax, view in zip(row, VIEWS):
            base = plot_globe(world, "#e0e0e0", ax=ax, view=view)
            plot_globe(result, "pop_est", ax=base.ax, view=view, norm="log", legend=False)
            ax.set_title(f"{name}, view {view}", fontsize=9)
    fig.tight_layout()
    fig.savefig(path, dpi=75)
    plt.close(fig)


with warnings.catch_warnings():
    warnings.simplefilter("ignore")
    flat = on_the_map(symbols(projected))
    flat_centroid = on_the_map(symbols(projected, layout="centroid"))
    sphere = symbols(world, projection="sphere")
    sphere_centroid = symbols(world, projection="sphere", layout="centroid")
    figure([("before: packing, flat", flat), ("after: packing, sphere", sphere)], HERE / "fig_before_after.png")
    figure(
        [("before: centroid, flat", flat_centroid), ("after: centroid, sphere", sphere_centroid)],
        HERE / "fig_centroid.png",
    )
