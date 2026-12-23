"""Figures of the report: the input outlines beside plot_tiling of a tile layout on the sphere."""

import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world

warnings.simplefilter("ignore")
world = load_world()
world["one"] = 1.0  # equal symbol sizes, so that the symbols show on every tile
outlines = world.to_crs(8857)


def figure(result, name, title, **kwargs):
    fig, (left, right) = plt.subplots(1, 2, figsize=(16, 4.8))
    result.plot_tiling(ax=right, **kwargs)
    right.set_title(title)
    outlines.plot(ax=left, facecolor="#e5e5e5", edgecolor="#555555", linewidth=0.4)
    left.set_title("input outlines (Equal Earth)")
    left.set_axis_off()
    left.set_aspect("equal")
    left.set_xlim(right.get_xlim())
    left.set_ylim(right.get_ylim())
    fig.tight_layout()
    fig.savefig(f"fig_{name}.png", dpi=110)
    plt.close(fig)


def tiles(**kwargs):
    return create_symbol_cartogram(world, "one", layout="tiles", projection="sphere", show_progress=False, **kwargs)


style = {"legend": False, "tile_edgecolor": "#777777"}
result = tiles()
figure(result, "world", "plot_tiling(), one tile per country", facecolor="continent", **style)
figure(
    result,
    "tiles_only",
    "plot_tiling(show_symbols=False)",
    show_symbols=False,
    tile_edgecolor="#777777",
    assigned_color="#9ecae1",
)
figure(tiles(group_by="continent"), "group_by", 'plot_tiling(), group_by="continent"', facecolor="continent", **style)

# globe view: an orthographic coordinate system centered on 30 degrees north, 20 degrees east
fig, (left, right) = plt.subplots(1, 2, figsize=(12, 6))
plot_globe(world, ax=left, view=(20, 30), facecolor="#e5e5e5", edgecolor="#555555", linewidth=0.4)
left.set_title("input outlines (same view)")
result.plot_tiling(ax=right, projection="+proj=ortho +lat_0=30 +lon_0=20", facecolor="continent", **style)
right.set_title('plot_tiling(projection="+proj=ortho +lat_0=30 +lon_0=20")', fontsize=11)
fig.tight_layout()
fig.savefig("fig_globe.png", dpi=110)
plt.close(fig)
