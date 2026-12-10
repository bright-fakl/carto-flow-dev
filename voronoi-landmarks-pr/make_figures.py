"""Landmarks in Voronoi cells by population: a grid per state, and the same for southern Africa."""
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow import data
from carto_flow.voronoi_cartogram import create_voronoi_cartogram, landmarks

HERE = Path(__file__).parent
warnings.filterwarnings("ignore")
us = data.load_us_census(population=True).reset_index(drop=True)
name = next(c for c in us.columns if "State" in c and "Abbr" not in c)


def points_in(g, per_region, seed=0):
    rng = np.random.default_rng(seed)
    pts, region = [], []
    for k, geom in enumerate(g.geometry):
        x0, y0, x1, y1 = geom.bounds
        q = rng.uniform((x0, y0), (x1, y1), (20 * per_region, 2))
        q = q[shapely.contains_xy(geom, q[:, 0], q[:, 1])][:per_region]
        pts += list(shapely.points(q))
        region += [k] * len(q)
    return gpd.GeoDataFrame(geometry=pts, crs=g.crs), np.array(region)


def measures(marks, region, new, g, cells):
    """Direction change between pairs of points of a region, order kept, share outside the cell."""
    a, b = shapely.get_coordinates(marks.geometry), shapely.get_coordinates(new.geometry)
    direction, order = [], []
    rng = np.random.default_rng(1)
    for k in range(len(g)):
        index = np.flatnonzero(region == k)
        i, j = index[rng.integers(0, len(index), (2, 3000))]
        keep = i != j
        u, v = a[j[keep]] - a[i[keep]], b[j[keep]] - b[i[keep]]
        turn = np.angle(v @ (1, 1j) / (u @ (1, 1j)))
        direction.append(np.median(np.degrees(np.abs(turn))))
        order.append(np.mean((np.sign(u) == np.sign(v)).all(axis=1)))
    outside = (~shapely.intersects(np.asarray(cells, dtype=object)[region], shapely.buffer(new.geometry.values, 1))).sum()
    return np.mean(direction), 100 * np.mean(order), np.max(direction), outside


marks, region = points_in(us, 200)
result = create_voronoi_cartogram(us, weights="Population", landmarks=marks)
print("US: direction %.1f deg, order %.0f %%, worst state %.1f deg, outside %d" % measures(marks, region, result.landmarks, us, result.cells))
landmarks.MAX_TURN = np.pi
free = create_voronoi_cartogram(us, weights="Population", landmarks=marks)
print("no turn limit: direction %.1f deg, order %.0f %%, worst state %.1f deg, outside %d" % measures(marks, region, free.landmarks, us, free.cells))
landmarks.MAX_TURN = np.radians(10)

shown = ["Florida", "Idaho", "Maryland", "Tennessee", "Texas", "California"]
fig, axes = plt.subplots(len(shown), 2, figsize=(8, 3.2 * len(shown)))
for row, state in enumerate(shown):
    k = int(np.flatnonzero(us[name] == state)[0])
    q = shapely.get_coordinates(marks.geometry)[region == k]
    x, y = ((q - q.min(0)) / np.ptp(q, axis=0)).T
    colors = np.column_stack([x, 0.4 + 0 * x, y])
    for ax, geom, pts, title in ((axes[row, 0], us.geometry[k], q, "input"),
                                 (axes[row, 1], result.cells[k], shapely.get_coordinates(result.landmarks.geometry)[region == k], "cell")):
        gpd.GeoSeries([geom]).plot(ax=ax, color="white", edgecolor="black", linewidth=0.8)
        ax.scatter(*pts.T, c=colors, s=7)
        ax.set_title(f"{state}: {title}")
        ax.set_aspect("equal")
        ax.axis("off")
fig.tight_layout()
fig.savefig(HERE / "fig_states.png", dpi=110)

world = data.load_world().to_crs("+proj=eqearth")
africa = world[world.name.isin(["South Africa", "Lesotho", "Namibia", "Botswana", "Zimbabwe", "Mozambique", "eSwatini"])]
africa = africa.reset_index(drop=True)
africa["geometry"] = shapely.make_valid(africa.geometry.values)
fig, axes = plt.subplots(2, 2, figsize=(14, 10))
for row, (g, kw) in enumerate(((us, dict(weights="Population")), (africa, dict()))):
    m, r = points_in(g, 40)
    out = create_voronoi_cartogram(g, landmarks=m, **kw)
    outside = measures(m, r, out.landmarks, g, out.cells)[3]
    for ax, geoms, pts, title in ((axes[row, 0], g.geometry, m, "input"),
                                  (axes[row, 1], gpd.GeoSeries(out.cells), out.landmarks, f"cells, {outside} of {len(m)} outside")):
        geoms.plot(ax=ax, color="white", edgecolor="black", linewidth=0.5)
        ax.scatter(pts.geometry.x, pts.geometry.y, c=plt.cm.tab20(r % 20), s=4)
        ax.set_title(title)
        ax.set_aspect("equal")
        ax.axis("off")
fig.tight_layout()
fig.savefig(HERE / "fig_maps.png", dpi=110)
