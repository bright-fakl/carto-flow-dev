"""Figures and numbers of the page. Run from a carto-flow checkout: python make_figures.py"""

import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow.data import load_us_states, load_world
from carto_flow.geo_utils import join_borders

HERE = Path(__file__).parent
warnings.filterwarnings("ignore", message="Geometry is in a geographic CRS")


def per_row(gdf, tolerance):
    """Every region simplified on its own, as a source of borders that do not match."""
    out = gdf.copy()
    out.geometry = gdf.geometry.simplify(tolerance).make_valid()
    return out


def mismatched(gdf):
    return int((~shapely.is_empty(shapely.coverage_invalid_edges(np.asarray(gdf.geometry.values)))).sum())


def overlap_and_holes(gdf):
    """Area covered twice and area of the holes of the union, in the units of an equal-area plane."""
    plane = gdf.to_crs("EPSG:6933").geometry.make_valid()
    union = shapely.union_all(np.asarray(plane.values))
    holes = sum(
        shapely.Polygon(ring).area for part in shapely.get_parts(union) for ring in part.interiors
    )
    return (plane.area.sum() - union.area) / 1e6, holes / 1e6


def draw(ax, gdf, window, title, aspect, points):
    colors = plt.get_cmap("tab10")
    for i, geometry in enumerate(gdf.geometry):
        if not geometry.intersects(box(*window)):
            continue
        for part in shapely.get_parts(geometry):
            x, y = part.exterior.xy
            ax.fill(x, y, color=colors(i % 10), alpha=0.35, lw=0)
            ax.plot(x, y, color=colors(i % 10), lw=1.2, marker="o" if points else None, ms=3)
    ax.set_xlim(window[0], window[2])
    ax.set_ylim(window[1], window[3])
    ax.set_aspect(aspect)
    ax.set_title(title, fontsize=10)
    ax.set_xticks([])
    ax.set_yticks([])


def pair(before, after, window, name, titles, aspect=1.0, points=True):
    fig, axes = plt.subplots(1, 2, figsize=(10, 5))
    draw(axes[0], before, window, titles[0], aspect, points)
    draw(axes[1], after, window, titles[1], aspect, points)
    fig.tight_layout()
    fig.savefig(HERE / name, dpi=130)
    plt.close(fig)


def widest_overlap(gdf, extent=np.inf):
    """The middle of the largest area, no longer than *extent*, that two regions share."""
    geometries = np.asarray(gdf.geometry.values)
    i, j = shapely.STRtree(geometries).query(geometries, predicate="intersects")
    keep = i < j
    shared = shapely.get_parts(shapely.intersection(geometries[i[keep]], geometries[j[keep]]))
    x0, y0, x1, y1 = shapely.bounds(shared).T
    shared = shared[np.maximum(x1 - x0, y1 - y0) <= extent]
    return shared[np.argmax(shapely.area(shared))].representative_point()


def report(label, before, after):
    same = sum(a is b for a, b in zip(before.geometry, after.geometry, strict=True))
    print(label, "rows", len(before), "unchanged", same, "mismatched", mismatched(before), "->", mismatched(after))
    print("   overlap, holes (km2):", overlap_and_holes(before), "->", overlap_and_holes(after))
    print("   invalid", int((~after.is_valid).sum()), "empty", int(after.is_empty.sum()))


def around(x, y, half):
    return (x - half, y - half, x + half, y + half)


# plane: US states in an equal-area projection, each simplified on its own by 2 km
states = per_row(load_us_states().to_crs("EPSG:5070"), 2000.0)
joined = join_borders(states, 4000.0)
report("states plane", states, joined)
center = widest_overlap(states, extent=50_000.0)
window = around(center.x, center.y, 40_000)
pair(states, joined, window, "plane.png", ("input, 80 km window", "join_borders, 4000 m"))

# globe: countries of South America in longitude and latitude, each simplified on its own by 0.1 degrees
world = load_world()
south = per_row(world[world["continent"] == "South America"], 0.1)
joined = join_borders(south, 25_000.0)
report("south america globe 25 km", south, joined)
center = widest_overlap(south)
window = around(center.x, center.y, 2)
pair(south, joined, window, "globe.png", ("input, 4 degree window", "join_borders, 25 km"))
pair(south, joined, (-82, -56, -34, 13), "globe_wide.png", ("input", "join_borders, 25 km"), points=False)

# limits: a tolerance larger than needed
larger = join_borders(south, 40_000.0)
report("south america globe 40 km", south, larger)
pair(joined, larger, (-59.5, -35.5, -56.5, -33.0), "limit_estuary.png", ("tolerance 25 km", "tolerance 40 km"))
larger = join_borders(south, 60_000.0)
report("south america globe 60 km", south, larger)
pair(joined, larger, (-56.0, 1.0, -53.0, 3.5), "limit_overlap.png", ("tolerance 25 km", "tolerance 60 km"))

# limit: a strait narrower than the tolerance is closed
strait = world[world["name"].isin(["Spain", "Morocco"])]
closed = join_borders(strait, 30_000.0)
report("gibraltar", strait, closed)
pair(strait, closed, (-7.5, 34.5, -3.5, 37.5), "limit_strait.png", ("input", "join_borders, 30 km"))
