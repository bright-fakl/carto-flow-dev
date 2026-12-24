"""When do boxes drawn with their corners only lose neighbors on the sphere? Run with the code of PR 446."""

import warnings

import geopandas as gpd
import numpy as np
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils.plane import to_plane
from carto_flow.symbol_cartogram.adjacency import find_neighbor_pairs
from carto_flow.symbol_cartogram.layouts._shapes import bordering_pairs, read_shapes

warnings.simplefilter("ignore")
R = 6371.0


def frame(geometries):
    return gpd.GeoDataFrame(geometry=list(geometries), crs="EPSG:4326")


def new_pairs(gdf, tolerance=None):
    return {(i, j) for i, j, _ in bordering_pairs(read_shapes(gdf)[0], tolerance)}


def flat_pairs(gdf):  # main and PR 440: the flat equal-area view, also read with longitude 180 in the middle
    plane = list(to_plane(gdf).geometry.values)
    around = 2 * np.pi * R * 1000
    shifted = [shapely.affinity.translate(g, xoff=around) if g.centroid.x < 0 else g for g in plane]
    return {(i, j) for shapes in (plane, shifted) for i, j, _ in find_neighbor_pairs(shapes)}


def bulge(lat, width):
    """How far the shortest path between two corners on a parallel runs toward the pole, in km."""
    phi = np.radians(lat)
    return R * (np.arctan2(np.tan(phi), np.cos(np.radians(width) / 2)) - phi)


print("## 1. distance between the shortest path and the parallel, km (middle of the edge)")
widths = (1, 2, 5, 10, 20, 45, 90)
print("latitude \\ edge length in degrees of longitude:", widths)
for lat in (10, 30, 45, 60, 75, 85):
    print(f"  {lat:>3}", [round(float(bulge(lat, w)), 2 if w < 3 else 0) for w in widths])


def rows(lat, width, pattern, height):
    """Two rows of boxes around the earth that meet along the parallel *lat*; returns boxes and the pairs across."""
    n = int(360 / width)
    low = [(-180 + k * width, -180 + (k + 1) * width) for k in range(n)]
    if pattern == "offset by half":  # same widths, corners in the middle of the other row's edges
        up = [(-180 + (k + 0.5) * width, -180 + (k + 1.5) * width) for k in range(n - 1)]
    else:  # "twice as wide"
        up = [(-180 + 2 * k * width, -180 + 2 * (k + 1) * width) for k in range(n // 2)]
    boxes = [shapely.box(a, lat - height, b, lat) for a, b in low]
    boxes += [shapely.box(a, lat, b, min(lat + height, 90)) for a, b in up]
    across = {
        (i, n + j)
        for i, (a, b) in enumerate(low)
        for j, (c, d) in enumerate(up)
        if min(b, d) - max(a, c) > 1e-9
    }
    return boxes, across


print("\n## 2. neighbor pairs across the shared parallel that are found (of those that meet in longitude/latitude)")
print("| latitude | width (deg) | pattern | gap km | tolerance km | corners only: new | corners only: flat view | points every 1 deg: new |")
print("|---|---|---|---|---|---|---|---|")
for lat in (0, 30, 45, 60, 75):
    for width in (5, 10, 20, 45):
        for pattern in ("offset by half", "twice as wide"):
            if 360 % (2 * width):
                continue
            boxes, across = rows(lat, width, pattern, min(10, width))
            coarse, fine = frame(boxes), frame(shapely.segmentize(boxes, 1.0))
            shapes = read_shapes(coarse)[0]
            diameter = 2 * np.sqrt(np.mean([s.area for s in shapes]) / np.pi) / 1000
            top = 2 * width if pattern == "twice as wide" else width
            gap = abs(float(bulge(lat, top) - bulge(lat, width))) if pattern == "twice as wide" else float(bulge(lat, width))
            found = [len(across & p) for p in (new_pairs(coarse), flat_pairs(coarse), new_pairs(fine))]
            print(f"| {lat} | {width} | {pattern} | {gap:.0f} | {0.01 * diameter:.0f} | "
                  + " | ".join(f"{f} of {len(across)}" for f in found) + " |")

print("\n## 3. realistic inputs: neighbor pairs as given against the same with points every 0.25 degrees")


def grid(width, height, lat0=-80, lat1=80):
    return [shapely.box(x, y, x + width, y + height) for y in np.arange(lat0, lat1, height) for x in np.arange(-180, 180, width)]


def reduced_grid():
    """Rows of 10 degrees with wider cells toward the poles, so that cells have about the same area."""
    cells = []
    for y in range(-80, 80, 10):
        n = max(int(round(36 * np.cos(np.radians(y + 5)) / 2)) * 2, 4)
        edges = np.linspace(-180, 180, n + 1)
        cells += [shapely.box(a, y, b, y + 10) for a, b in zip(edges[:-1], edges[1:], strict=True)]
    return cells


def longest_edge(gdf):
    xy, ring = shapely.get_coordinates(shapely.get_rings(shapely.get_parts(gdf.geometry.values)), return_index=True)
    d = np.abs(np.diff(xy[:, 0]))[ring[1:] == ring[:-1]]
    d = d[d < 180]
    return d.max(), int((d > 5).sum())


world = load_world()[["geometry"]]
states = load_us_census().to_crs(4326)[["geometry"]]
cases = {
    "Natural Earth 1:110m countries": world,
    "US states": states,
    "lon/lat grid 10 x 10 deg": frame(grid(10, 10)),
    "lon/lat grid 30 x 20 deg": frame(grid(30, 20)),
    "reduced grid (equal-area cells)": frame(reduced_grid()),
}
print("| input | longest edge (deg of longitude), edges over 5 deg | pairs: as given / densified | lost as given | gained as given | flat view: lost / gained against densified |")
print("|---|---|---|---|---|---|")
for name, gdf in cases.items():
    fine = gdf.set_geometry(gdf.geometry.segmentize(0.25))
    a, b, f = new_pairs(gdf), new_pairs(fine), flat_pairs(gdf)
    longest, many = longest_edge(gdf)
    print(f"| {name} | {longest:.1f}, {many} | {len(a)} / {len(b)} | {len(b - a)} | {len(a - b)} | {len(b - f)} / {len(f - b)} |")

print("\n## 4. a tolerance instead: 45 degree boxes at 60 degrees, twice as wide above")
for width in (45,):
    boxes, across = rows(60, width, "twice as wide", 10)
    coarse = frame(boxes)
    shapes = read_shapes(coarse)[0]
    default = 0.02 * np.sqrt(np.mean([s.area for s in shapes]) / np.pi)
    for factor in (1, 3, 10, 30, 40):
        got = new_pairs(coarse, default * factor)
        print(f"  width {width}: tolerance {default * factor / 1000:.0f} km: {len(across & got)} of {len(across)} across found, "
              f"{len(got)} pairs in all (densified: {len(new_pairs(frame(shapely.segmentize(boxes, 1.0))))})")

print("\n  pairs that differ:")
for name in ("Natural Earth 1:110m countries", "reduced grid (equal-area cells)"):
    gdf = cases[name]
    a, b = new_pairs(gdf), new_pairs(gdf.set_geometry(gdf.geometry.segmentize(0.25)))
    if name.startswith("Natural"):
        names = list(load_world().name)
        print("  ", name, [(names[i], names[j]) for i, j in a ^ b])
    else:
        print("  ", name, "latitudes of the lost pairs:", sorted({(gdf.geometry.iloc[i].bounds[1], gdf.geometry.iloc[j].bounds[1]) for i, j in b - a}))
