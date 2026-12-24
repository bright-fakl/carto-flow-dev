"""Figures of the page. Run with carto-flow on the path: ``python figures.py``.

``premorph.png`` also needs the cells of the base branch: run ``python figures.py base`` there first, which writes
``base_cells.pkl``.
"""

import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.voronoi_cartogram import SphereBackend, VoronoiOptions, create_voronoi_cartogram

warnings.simplefilter("ignore")
FLOW = MorphOptions.preset_balanced().copy_with(n_iter=400, show_progress=False)
OPTIONS = VoronoiOptions(n_iter=30)


def states():
    frame = load_us_census(population=True)
    return frame[~frame["State Name"].isin(["Alaska", "Hawaii", "Puerto Rico"])].to_crs("EPSG:4326")


def world():
    frame = load_world()
    return frame[frame.pop_est > 0]


def premorphed(frame, column):
    return create_voronoi_cartogram(
        frame,
        weights=column,
        options=OPTIONS,
        backend=SphereBackend(resolution=200),
        projection="sphere",
        premorph=True,
        validate=False,
    ).to_geodataframe()


def panel(ax, frame, crs, title, outline=None):
    out = frame.to_crs(crs)
    out.plot(ax=ax, column=np.arange(len(out)) % 17, cmap="tab20", edgecolor="white", linewidth=0.3)
    if outline is not None:
        outline.to_crs(crs).boundary.plot(ax=ax, color="black", linewidth=0.3, alpha=0.5)
    ax.set_title(title, fontsize=9)
    ax.set_axis_off()


def grid(rows, columns, height):
    fig, axes = plt.subplots(rows, columns, figsize=(3.6 * columns, height * rows), squeeze=False)
    return fig, axes


def save(fig, name):
    fig.tight_layout()
    fig.savefig(name, dpi=130)
    plt.close(fig)


DATA = (("US states, population", states, "Population", "ESRI:102003", 2.6),
        ("world countries, population", world, "pop_est", "EPSG:8857", 2.1))

if sys.argv[1:] == ["base"]:
    with open("base_cells.pkl", "wb") as file:
        pickle.dump([premorphed(load(), column) for _, load, column, _, _ in DATA], file)
    sys.exit()

# a flow result in the plane, passed on
frame = states()
flow = create_flow_cartogram(frame, "Population", options=FLOW)
passed = create_voronoi_cartogram(flow, weights="Population", options=OPTIONS)
polygons = create_voronoi_cartogram(flow.to_geodataframe(), weights="Population", options=OPTIONS)
same = create_voronoi_cartogram(
    flow.to_geodataframe(), weights="Population", options=OPTIONS, projection=flow.projection
)
fig, axes = grid(1, 5, 2.8)
crs = "ESRI:102003"
panel(axes[0, 0], frame, crs, "input")
panel(axes[0, 1], flow.to_geodataframe(), crs, "flow result")
panel(axes[0, 2], passed.to_geodataframe(), crs, "Voronoi(flow)", frame)
panel(axes[0, 3], same.to_geodataframe(), crs, "Voronoi(polygons,\nprojection of the flow)", frame)
panel(axes[0, 4], polygons.to_geodataframe(), crs, "Voronoi(polygons), 'auto'", frame)
save(fig, "chain_plane.png")

# a flow result on the sphere, passed on
fig, axes = grid(2, 4, 2.4)
for row, (name, load, column, crs, _) in zip(axes, DATA, strict=True):
    frame = load()
    flow = create_flow_cartogram(frame, column, options=FLOW, projection="sphere")
    kwargs = {"weights": column, "options": OPTIONS, "backend": SphereBackend(resolution=200), "validate": False}
    panel(row[0], frame, crs, f"{name}: input")
    panel(row[1], flow.to_geodataframe(line_tolerance=5000), crs, "flow result")
    result = create_voronoi_cartogram(flow, **kwargs)
    panel(row[2], result.to_geodataframe(), crs, "Voronoi(flow)", frame)
    result = create_voronoi_cartogram(flow.to_geodataframe(), projection="sphere", **kwargs)
    panel(row[3], result.to_geodataframe(), crs, "Voronoi(polygons)", frame)
save(fig, "chain_sphere.png")

# premorph=True on the sphere, base and branch
with open("base_cells.pkl", "rb") as file:
    base = pickle.load(file)
fig, axes = grid(2, 3, 2.6)
for row, before, (name, load, column, crs, _) in zip(axes, base, DATA, strict=True):
    frame = load()
    panel(row[0], frame, crs, f"{name}: input")
    panel(row[1], before, crs, "premorph=True, base", frame)
    panel(row[2], premorphed(frame, column), crs, "premorph=True, this branch", frame)
save(fig, "premorph.png")

# the landmarks of a flow result, passed on
import shapely

cities = {"Los Angeles": (-118.2, 34.1), "Seattle": (-122.3, 47.6), "Denver": (-105.0, 39.7),
          "Houston": (-95.4, 29.8), "Chicago": (-87.6, 41.9), "Miami": (-80.2, 25.8), "Boston": (-71.1, 42.4)}
cities = gpd.GeoDataFrame(geometry=shapely.points(list(cities.values())), crs="EPSG:4326")
frame = states()
flow = create_flow_cartogram(frame, "Population", options=FLOW, landmarks={"cities": cities})
result = create_voronoi_cartogram(flow, weights="Population", options=OPTIONS)
fig, axes = grid(1, 3, 3.0)
panels = (("input", frame, cities), ("flow result", flow.to_geodataframe(), flow.landmarks["cities"]),
          ("Voronoi(flow)", result.to_geodataframe(), result.landmarks["cities"]))
for ax, (title, shapes, points) in zip(axes[0], panels, strict=True):
    panel(ax, shapes, "ESRI:102003", title, None if title == "input" else frame)
    points.to_crs("ESRI:102003").plot(ax=ax, color="white", edgecolor="black", markersize=30, zorder=5)
save(fig, "landmarks.png")
