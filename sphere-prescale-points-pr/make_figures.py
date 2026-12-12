"""World flow cartogram on the sphere with landmarks: without and with prescale_components.

Writes fig_points.png and prints the share of points that end in the region they started in.
"""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
world = load_world()
# points spread over the earth by area, those on land kept
rng = np.random.default_rng(0)
lon = rng.uniform(-180, 180, 6000)
lat = np.degrees(np.arcsin(rng.uniform(-1, 1, 6000)))
points = shapely.points(lon, lat)
point, region = world.sindex.query(points, predicate="within")
marks = gpd.GeoDataFrame({"region": region}, geometry=points[point], crs="EPSG:4326")
antarctica = int(np.flatnonzero(world.name == "Antarctica")[0])
south = "+proj=laea +lat_0=-90 +lon_0=0 +datum=WGS84"
disc = shapely.points([0], [0])[0].buffer(5.2e6)

fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))


def draw(ax, regions, marks_xy, title):
    frame = regions.to_crs(south).clip(disc)
    frame.plot(ax=ax, color=["#f2c46d" if i == antarctica else "#d9dee3" for i in frame.index], edgecolor="white")
    inside = marks_xy.to_crs(south)
    inside = inside[inside.within(disc)]
    ax.plot(inside.geometry.x, inside.geometry.y, ".", markersize=3, color="#b03030")
    # every panel is zoomed to Antarctica: its morphed area is a small part of its area in the input
    own = frame.loc[[antarctica]]
    own.boundary.plot(ax=ax, color="#8a5a00", linewidth=0.8)
    x0, y0, x1, y1 = own.total_bounds
    cx, cy, half = (x0 + x1) / 2, (y0 + y1) / 2, 0.6 * max(x1 - x0, y1 - y0)
    ax.set_title(f"{title}: {2 * half / 1000:,.0f} km across", fontsize=10)
    ax.set_xlim(cx - half, cx + half)
    ax.set_ylim(cy - half, cy + half)
    ax.set_aspect("equal")
    ax.set_axis_off()


draw(axes[0], world, marks[marks.region == antarctica], "input")
for ax, prescale in zip(axes[1:], (False, True), strict=True):
    result = create_flow_cartogram(
        world,
        "pop_est",
        landmarks=marks,
        options=MorphOptions(domain="sphere", prescale_components=prescale, show_progress=False),
    )
    regions = result.to_geodataframe()
    moved = gpd.GeoDataFrame(marks[["region"]], geometry=list(result.get_landmarks()), crs="EPSG:4326")
    home = regions.geometry.values[moved.region.to_numpy()]
    # in the equal-area plane, with a tolerance of 1 km for points on a border
    inside = shapely.dwithin(
        gpd.GeoSeries(home, crs="EPSG:4326").to_crs("ESRI:54034").values,
        moved.to_crs("ESRI:54034").geometry.values,
        1000,
    )
    cap = moved.region == antarctica
    print(
        f"prescale={prescale}: {inside.mean():.1%} of {len(moved)} points in their region, "
        f"Antarctica {inside[cap].mean():.1%} of {cap.sum()}, iterations {result.last.iteration}, "
        f"mean error {result.get_errors().mean_error_pct:.1f} %"
    )
    draw(ax, regions, moved[cap], f"prescale_components={prescale}")
fig.tight_layout()
fig.savefig(HERE / "fig_points.png", dpi=80)
