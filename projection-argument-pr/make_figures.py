"""Figures: longitude/latitude input computed as given (before, projection=None) and with projection="auto" (after).

Run with PYTHONPATH=<carto-flow>/src from any folder; the figures are written next to this file.
"""

import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from shapely.geometry import box

from carto_flow import compact_coverage
from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils import equal_area_crs, geodesic_area
from carto_flow.noncontiguous_cartogram import create_noncontiguous_cartogram
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

warnings.filterwarnings("ignore")
HERE = Path(__file__).parent
world = load_world()
METHODS = {
    "Flow": lambda g, **k: create_flow_cartogram(g, "pop_est", options=MorphOptions(show_progress=False), **k),
    "Noncontiguous": lambda g, **k: create_noncontiguous_cartogram(g, "pop_est", **k),
    "Voronoi": lambda g, **k: create_voronoi_cartogram(g, weights="pop_est", **k),
    "Compaction": lambda g, **k: compact_coverage(g, 0.5, **k),
}


def errors(name, gdf, out):
    """Relative error (%) of the areas on the earth against the target of the method."""
    area = geodesic_area(out)
    if name == "Compaction":
        return np.abs(area / geodesic_area(gdf) - 1) * 100
    ratio = area / gdf["pop_est"].to_numpy()
    if name == "Noncontiguous":  # one density for all regions
        return np.abs(ratio / np.median(ratio) - 1) * 100
    return np.abs(ratio * gdf["pop_est"].sum() / area.sum() - 1) * 100


for continent in ["Africa", "Europe"]:
    gdf = world[(world.continent == continent) & (world.name != "Russia")]
    view = equal_area_crs("laea", data=gdf)
    fig, axes = plt.subplots(2, 4, figsize=(18, 10))
    for column, (name, method) in enumerate(METHODS.items()):
        for row, (label, kwargs) in enumerate([("before", {"projection": None}), ("after", {})]):
            out = method(gdf, **kwargs).to_geodataframe()
            e = errors(name, gdf, out)
            ax = axes[row, column]
            out.to_crs(view).plot(ax=ax, color="#9ecae1", edgecolor="#333333", linewidth=0.4)
            ax.set_title(f"{name}, {label}\nmedian error {np.median(e):.1f} %, max {e.max():.0f} %", fontsize=11)
            ax.set_axis_off()
            ax.set_aspect("equal")
            if continent == "Europe":  # the mainland; overseas territories fall outside
                frame = gpd.GeoSeries([box(-24, 35, 40, 71).segmentize(1)], crs="EPSG:4326").to_crs(view)
                x0, y0, x1, y1 = frame.total_bounds
                ax.set_xlim(x0, x1)
                ax.set_ylim(y0, y1)
            print(continent, name, label, round(float(np.median(e)), 2), round(float(e.max()), 1))
    fig.tight_layout()
    fig.savefig(HERE / f"fig_{continent.lower()}.png", dpi=90)
    plt.close(fig)

# The whole earth with landmarks and pre-scaling, which the flow cartogram supports on the sphere: before, the
# calculation such a call used to fall back to (Equal Earth); after, the default (the sphere).
cities = gpd.GeoDataFrame(
    geometry=gpd.points_from_xy([-74.0, -0.1, 31.2, 77.2, 116.4, 151.2], [40.7, 51.5, 30.0, 28.6, 39.9, -33.9]),
    crs="EPSG:4326",
)
options = MorphOptions(show_progress=False, prescale_components=True)
fig, axes = plt.subplots(1, 2, figsize=(18, 5.5))
for ax, (label, projection) in zip(axes, [("before: Equal Earth", "EPSG:8857"), ("after: the sphere", "auto")]):
    result = create_flow_cartogram(world, "pop_est", landmarks=cities, options=options, projection=projection)
    if projection == "auto":
        out = result.to_geodataframe()
        drawn = out.to_crs("EPSG:8857")
        area = geodesic_area(out)
        marks = gpd.GeoSeries(result.get_landmarks(), crs=out.crs).to_crs("EPSG:8857")
    else:
        # some vertices lie outside the outline of Equal Earth, so the result has no longitude and latitude
        drawn = gpd.GeoDataFrame(geometry=list(result._computed_geometry()), crs="EPSG:8857")
        area = drawn.area.to_numpy()
        marks = gpd.GeoSeries(result._computed_landmarks(), crs="EPSG:8857")
    share = world["pop_est"].to_numpy() / world["pop_est"].sum()
    e = np.abs(area / area.sum() / share - 1) * 100
    drawn.plot(ax=ax, color="#9ecae1", edgecolor="#333333", linewidth=0.3)
    marks.plot(ax=ax, color="#d62728", markersize=25, zorder=3)
    ax.set_title(f"World, landmarks and pre-scaling, {label}\nmedian error {np.median(e):.1f} %", fontsize=11)
    ax.set_axis_off()
    print("World", label, result.projection if isinstance(result.projection, str) else result.projection.name,
          round(float(np.median(e)), 2), round(float(e.max()), 1))
fig.tight_layout()
fig.savefig(HERE / "fig_world.png", dpi=90)
plt.close(fig)
