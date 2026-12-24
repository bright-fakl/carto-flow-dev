"""The tiny part of issue 426 and a flow with it: input beside the result before and after the fix.

Run once per library version with PYTHONPATH set to its source, then once with "plot":
    python figure.py before; python figure.py after; python figure.py plot
"""

import pickle
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.geo_utils.plane import lonlat_to_plane, to_plane

tiny = shapely.Polygon(
    [(38.00465589955672, -84.7644836341624), (38.00464836833983, -84.76448386071255),
     (38.004657122478726, -84.76448359533208)]
)
regions = gpd.GeoDataFrame(
    {"v": [1.0, 1.0]},
    geometry=[shapely.MultiPolygon([tiny, shapely.box(0, 0, 20, 20)]), shapely.box(40, 0, 60, 20)],
    crs=4326,
)
if sys.argv[1] != "plot":
    plane = to_plane(gpd.GeoDataFrame(geometry=[tiny], crs=4326)).geometry.iloc[0]
    run = create_flow_cartogram(regions, "v", projection="sphere", options=MorphOptions(show_progress=False))
    out = (plane, run.to_geodataframe().geometry, str(run.status.value), run.get_errors().max_error_pct)
    with open(sys.argv[1] + ".pkl", "wb") as file:
        pickle.dump(out, file)
    sys.exit()

results = {name: pickle.load(open(name + ".pkl", "rb")) for name in ("before", "after")}
fig, axes = plt.subplots(2, 3, figsize=(13, 7))


def draw(ax, series, title):
    series.plot(ax=ax, color=["#88aacc", "#ddaa77"][: len(series)], edgecolor="black", linewidth=0.6)
    ax.set_title(title, fontsize=10)


def tiny_ring(ax, ring, title):
    """the ring about its first vertex, the two axes scaled independently"""
    xy = shapely.get_coordinates(ring)
    xy = (xy - xy[0]) * 100.0
    ax.fill(*xy.T, color="#88aacc", edgecolor="black", linewidth=0.8)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("cm", fontsize=8)
    ax.tick_params(labelsize=7)


input_plane = shapely.transform(tiny, lonlat_to_plane)
tiny_ring(axes[0, 0], input_plane, "input: a polygon of 8.8e-6 m2\n(drawn about its first vertex)")
before = results["before"][0]
draw(axes[0, 1], gpd.GeoSeries([before]), f"before: what to_plane returns\nthe whole earth, {before.area:.3g} m2")
axes[0, 1].tick_params(labelsize=7)
after = results["after"][0]
tiny_ring(axes[0, 2], after, f"after: what to_plane returns\n{after.area:.3g} m2")
draw(axes[1, 0], regions.geometry, "input of the flow: two regions, equal values\n(blue has the tiny part)")
for ax, (name, (_, geometry, status, error)) in zip(axes[1, 1:], results.items(), strict=True):
    draw(ax, geometry, f"{name}: {status}, largest area error {error:.3g} %")
    regions.boundary.plot(ax=ax, color="red", linewidth=0.8, linestyle="--")
for ax in axes[1]:
    ax.set_xlim(-180, 180)
    ax.set_ylim(-90, 90)
    ax.set_aspect("equal")
fig.tight_layout()
fig.savefig("tiny_part.png", dpi=110)
