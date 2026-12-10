"""Figure of the page: the same longitude/latitude result drawn on a world map and on an orthographic globe,
without and with clipping to the visible hemisphere. Run from a carto-flow checkout:
uv run python make_rendering_figure.py."""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import shapely

from carto_flow.data import load_world
from carto_flow.geo_utils import to_lonlat
from carto_flow.proportional_cartogram import partition_geometries

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world(max_segment_length=1.0)
result = partition_geometries(world.assign(share=0.4), "share", local_equal_area=True)
layers = [(world, "#e4e4e4"), (result.set_geometry("geometry_share"), "#4a78b5")]

center = (150, 40)
ortho = pyproj.CRS(f"+proj=ortho +lon_0={center[0]} +lat_0={center[1]} +ellps=WGS84")
# visible hemisphere: a disk of just under the earth radius in an azimuthal projection about the same center
angle = np.linspace(0, 2 * np.pi, 721)
radius = 0.995 * 6371000 * np.pi / 2
aeqd = pyproj.CRS(f"+proj=aeqd +lon_0={center[0]} +lat_0={center[1]} +ellps=WGS84")
disk = shapely.Polygon(np.column_stack([radius * np.cos(angle), radius * np.sin(angle)]))
visible = to_lonlat(disk, aeqd, densify=100_000)

# two halves of the earth on either side of the cut of a map centered on 150 E, which is at 30 W
halves = [shapely.box(-180, -90, -30.001, 90), shapely.box(-29.999, -90, 180, 90)]

fig = plt.figure(figsize=(16, 9))
grid = fig.add_gridspec(2, 6)
axes = [fig.add_subplot(grid[0, :3]), fig.add_subplot(grid[0, 3:]), fig.add_subplot(grid[1, :2]),
        fig.add_subplot(grid[1, 2:4]), fig.add_subplot(grid[1, 4:])]
titles = ["Equal Earth, lon_0 = 150: to_crs", "Equal Earth, lon_0 = 150: cut at 30 W, then to_crs",
          "Equal Earth, lon_0 = 0: to_crs", "orthographic: to_crs", "orthographic: clipped to the visible side"]
pacific = "+proj=eqearth +lon_0=150"
for frame, color in layers:
    style = {"color": color, "edgecolor": "k", "linewidth": 0.1}
    frame.to_crs(pacific).plot(ax=axes[0], **style)
    for half in halves:
        part = frame.geometry.intersection(half)
        part[~part.is_empty].to_crs(pacific).plot(ax=axes[1], **style)
    frame.to_crs("EPSG:8857").plot(ax=axes[2], **style)
    frame.to_crs(ortho).plot(ax=axes[3], **style)
    clipped = frame.geometry.intersection(visible)
    clipped[~clipped.is_empty].to_crs(ortho).plot(ax=axes[4], **style)
for ax, title in zip(axes, titles, strict=True):
    ax.set_title(title)
    ax.set_axis_off()
    ax.set_aspect("equal")
fig.tight_layout()
fig.savefig(OUT / "fig_rendering.png", dpi=100)
