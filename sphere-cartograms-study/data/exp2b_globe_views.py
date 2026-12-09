"""Globe views of the CEA + Laplace-Beltrami cartogram of experiment 2 (mode "sphere"), against the input.

Boundaries are drawn as lines in orthographic views (great-circle edges are approximated by the 25 km
densification of experiment 2); hidden points are dropped.

Run after exp2: PYTHONPATH=src python study_sphere/exp2b_globe_views.py
"""

import sys

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pyproj
import shapely

sys.path.insert(0, "study_sphere")
from common import SPHERE_LL, R, load_world

VIEWS = [(180, 30, "Pacific / antimeridian"), (90, 90, "North Pole"), (20, 20, "Africa / Europe")]
inp = load_world(drop_antarctic=True)
out = gpd.read_parquet("study_sphere/exp2_sphere_lonlat.parquet")


def draw(ax, gdf, lon0, lat0, color):
    tr = pyproj.Transformer.from_crs(SPHERE_LL, f"+proj=ortho +R={R} +lon_0={lon0} +lat_0={lat0}", always_xy=True)
    for g in gdf.geometry:
        if g is None:
            continue
        for ring in shapely.get_rings(shapely.get_parts(g)):
            xy = shapely.get_coordinates(ring)  # already dense (25 km); no lon/lat segmentize (it would follow parallels across the antimeridian)
            x, y = tr.transform(xy[:, 0], xy[:, 1])
            x = np.where(np.isfinite(x) & (np.abs(x) < 1e20), x, np.nan)
            y = np.where(np.isfinite(y) & (np.abs(y) < 1e20), y, np.nan)
            # a jump of more than 2000 km between neighbors is a wrap of the longitudes, not an edge
            jump = np.hypot(np.diff(x), np.diff(y)) > 2e6
            x = np.insert(x, np.where(jump)[0] + 1, np.nan)
            y = np.insert(y, np.where(jump)[0] + 1, np.nan)
            ax.plot(x, y, color=color, lw=0.4)
    ax.add_patch(plt.Circle((0, 0), R, fill=False, color="0.5"))
    ax.set_aspect("equal")
    ax.set_xlim(-1.02 * R, 1.02 * R)
    ax.set_ylim(-1.02 * R, 1.02 * R)
    ax.set_axis_off()


fig, axs = plt.subplots(2, 3, figsize=(15, 10))
for col, (lo, la, title) in enumerate(VIEWS):
    draw(axs[0, col], inp, lo, la, "k")
    axs[0, col].set_title(f"input, {title}", fontsize=10)
    draw(axs[1, col], out, lo, la, "C2")
    axs[1, col].set_title(f"population cartogram on the sphere, {title}", fontsize=10)
fig.suptitle("Flow cartogram with the Laplace-Beltrami operator on a CEA grid, mapped back to the sphere (orthographic views)")
fig.tight_layout()
fig.savefig("study_sphere/exp2b_globe_views.png", dpi=110)
