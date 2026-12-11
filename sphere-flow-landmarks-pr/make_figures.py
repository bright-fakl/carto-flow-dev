# Landmarks carried by the whole-earth flow cartogram (MorphOptions(domain="sphere"), grid 256, world by pop_est):
# fig_globes.png    landmarks before and after on four globe views (Africa/Europe, north pole, longitude 180, south pole),
# fig_flat.png      the same on the flat map (longitude and latitude, as returned by to_geodataframe and get_landmarks),
# fig_conformity.png  a landmark on a region vertex against that vertex, and landmarks outside every region.
# Landmarks: 700 points uniform in the land (seed 0), a meridian line that passes 5 degrees from the north pole, the equator from 100E to
# 100W across longitude 180, a polygon across longitude 180, a polygon around the south pole, a polygon in Africa and
# three points in the ocean.
#
# Usage, from a carto-flow checkout of sphere-flow-landmarks (bundled data only):
#   uv run python make_figures.py        (writes fig_*.png next to this file)

import os
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, box

warnings.simplefilter("ignore")

from carto_flow import plot_globe  # noqa: E402
from carto_flow.data import load_world  # noqa: E402
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
VIEWS = [("Africa and Europe", (20, 25)), ("north pole", (0, 80)), ("longitude 180", (180, 5)), ("south pole", (0, -80))]
KINDS = {"point": "#d62728", "line": "#1f77b4", "polygon": "#2ca02c", "ocean": "#9467bd"}


def landmarks(world):
    rng = np.random.default_rng(0)
    land = world[(world.geometry.centroid.y > -60)]
    areas = shapely.area(land.geometry.values)
    points = []
    for i in rng.choice(len(land), 700, p=areas / areas.sum()):
        g = land.geometry.iloc[i]
        minx, miny, maxx, maxy = g.bounds
        while True:
            p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
            if g.contains(p):
                points.append(p)
                break
    lines = [
        shapely.segmentize(LineString([(-60, 60), (-60, 85), (120, 85), (120, 60)]), 1.0),
        shapely.segmentize(LineString([(100, 0), (260, 0)]), 2.0),
    ]
    cap = Polygon([(-180, -75), (-90, -75), (0, -75), (90, -75), (180, -75), (180, -90), (-180, -90)])
    polygons = [box(170, -25, 200, -5), cap, box(15, -10, 30, 5)]
    ocean = [Point(-30, 0), Point(-150, 40), Point(70, -30)]
    geoms = points + lines + polygons + ocean
    kind = ["point"] * len(points) + ["line"] * 2 + ["polygon"] * 3 + ["ocean"] * 3
    return gpd.GeoDataFrame({"kind": kind}, geometry=geoms, crs="EPSG:4326")


def globe(ax, regions, marks, view, title):
    plot_globe(regions, "#eeeeee", view=view, ax=ax, legend=False, graticule=30)
    for kind, color in KINDS.items():
        part = marks[marks.kind == kind]
        if kind in ("point", "ocean"):
            plot_globe(part, color, view=view, ax=ax, legend=False, graticule=None, markersize=6 if kind == "point" else 40)
        elif kind == "line":  # plot_globe draws polygons and points: lines are drawn as narrow polygons
            thin = part.copy()
            thin["geometry"] = part.geometry.buffer(0.5, cap_style="flat")
            plot_globe(thin, color, view=view, ax=ax, legend=False, graticule=None, edgecolor=color, linewidth=0.5)
        else:
            plot_globe(part, color, view=view, ax=ax, legend=False, graticule=None, alpha=0.5, edgecolor=color, linewidth=1.2)
    ax.set_title(title, fontsize=9)


def main():
    world = load_world()
    world = world[world.pop_est > 0].reset_index(drop=True)
    marks = landmarks(world)
    cartogram = create_flow_cartogram(
        world, "pop_est", landmarks=marks, options=MorphOptions(domain="sphere", grid=256, show_progress=False)
    )
    result = cartogram.to_geodataframe()
    after = marks.copy()
    after["geometry"] = list(cartogram.get_landmarks())
    print(cartogram, "landmarks", len(after))

    fig, axes = plt.subplots(2, 4, figsize=(16, 8.4))
    for j, (name, view) in enumerate(VIEWS):
        globe(axes[0, j], world, marks, view, f"before, {name}")
        globe(axes[1, j], result, after, view, f"after, {name}")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_globes.png"), dpi=110)

    # the flat map: longitude and latitude, as returned by to_geodataframe and get_landmarks
    fig, axes = plt.subplots(2, 1, figsize=(14, 8.6))
    for ax, regions, m, title in [(axes[0], world, marks, "before"), (axes[1], result, after, "after")]:
        regions.plot(ax=ax, color="#eeeeee", edgecolor="#888888", linewidth=0.3)
        for kind, color in KINDS.items():
            part = m[m.kind == kind]
            if kind in ("point", "ocean"):
                part.plot(ax=ax, color=color, markersize=4 if kind == "point" else 30)
            elif kind == "line":
                part.plot(ax=ax, color=color, linewidth=1.5)
            else:
                part.plot(ax=ax, color=color, alpha=0.5, edgecolor=color)
        ax.set_xlim(-180, 180)
        ax.set_ylim(-90, 90)
        ax.set_title(f"{title}: longitude and latitude, the cut at longitude 180 is the left and right edge", fontsize=10)
        ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_flat.png"), dpi=100)

    # landmarks outside every region and landmarks on region vertices
    from carto_flow.flow_cartogram.sphere import plane_to_lonlat, to_plane

    plane_regions = to_plane(world)
    index = int(np.argmax(shapely.area(plane_regions.geometry.values)))
    index = list(world.name).index("Brazil") if "Brazil" in set(world.name) else index
    start = shapely.get_coordinates(plane_regions.geometry.iloc[index])[::40]
    vertex_marks = gpd.GeoDataFrame(geometry=[Point(*c) for c in plane_to_lonlat(start)], crs="EPSG:4326")
    both = create_flow_cartogram(
        world, "pop_est", landmarks=vertex_marks, options=MorphOptions(domain="sphere", grid=256, show_progress=False)
    )
    moved = shapely.get_coordinates(np.asarray(both.best.landmarks, dtype=object))
    ring = shapely.get_coordinates(np.asarray(both.get_geometry(), dtype=object)[index])[::40]
    err = np.linalg.norm(moved - ring, axis=1)
    print("landmarks on vertices of", world.name[index], "differ from the vertex by at most", err.max(), "m")
    fig, ax = plt.subplots(figsize=(7, 6))
    gpd.GeoSeries([np.asarray(both.get_geometry(), dtype=object)[index]]).plot(ax=ax, color="#eeeeee", edgecolor="#888888")
    ax.plot(*ring.T, "o", mfc="none", ms=9, label="vertices of the region after the morph")
    ax.plot(*moved.T, "x", ms=6, label="landmarks that started on the vertices")
    ax.legend(fontsize=8)
    ax.set_title(f"{world.name[index]}: largest difference {err.max():.2g} m", fontsize=10)
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig(os.path.join(HERE, "fig_conformity.png"), dpi=100)


if __name__ == "__main__":
    main()
