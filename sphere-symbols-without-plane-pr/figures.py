"""Figures from the pickles of run.py: python figures.py OUT_DIR, with today.pkl, fixed.pkl and new.pkl here."""

import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.symbol_cartogram.layouts._shapes import bordering_pairs, lonlat, read_shapes
from carto_flow.geo_utils.plane import to_plane
from carto_flow.symbol_cartogram.adjacency import find_neighbor_pairs
from run import across_180, points, polar, us, world

warnings.simplefilter("ignore")
out = sys.argv[1]
runs = {k: pickle.load(open(f"{k}.pkl", "rb")) for k in ("today", "fixed", "new")}
inputs = {"world": world(), "polar": polar(), "across_180": across_180(), "us": us(), "points": points()}
views = {
    "world": "+proj=eqearth",
    "polar": "+proj=laea +lat_0=90 +lon_0=0",
    "across_180": "+proj=laea +lat_0=48 +lon_0=180",
    "us": "+proj=laea +lat_0=40 +lon_0=-97",
    "points": "+proj=eqearth",
}
cmap = plt.get_cmap("hsv")


def colors(name):
    g = inputs[name].geometry
    x = np.array([p.centroid.x for p in g])
    rank = np.argsort(np.argsort(x))
    # neighbors in longitude get clearly different colors, the same in every panel
    return np.array([cmap((r * 0.381966) % 1.0) for r in rank])


def project(geometries, name):
    s = gpd.GeoSeries(shapely.segmentize(np.asarray(geometries, dtype=object), 1.0), crs=4326)
    if name == "polar":
        s = s.clip_by_rect(-180, 0, 180, 90)
    return s.to_crs(views[name])


def draw(ax, geometries, fill, name, edge="black"):
    s = project(geometries, name)
    keep = ~(s.is_empty | s.isna()).to_numpy()
    s[keep].plot(ax=ax, color=np.asarray(fill)[keep], edgecolor=edge, linewidth=0.25)


def panel_input(ax, name):
    if name == "points":
        ax.set_title("input: 14 points")
        draw(ax, [shapely.box(-180, -90, 180, 90)], ["#f4f4f4"], name)
        project(inputs[name].geometry.values, name).plot(ax=ax, color=colors(name), markersize=18)
    else:
        ax.set_title("input outline")
        draw(ax, inputs[name].geometry.values, colors(name), name)


def figure(name, layout, columns, file, note=""):
    fig, axes = plt.subplots(1, 1 + len(columns), figsize=(5.2 * (1 + len(columns)), 4.4 if name == "world" else 5.2))
    panel_input(axes[0], name)
    for ax, (key, title) in zip(axes[1:], columns, strict=True):
        e = runs[key][name, layout]
        fill = colors(name)[e["owner"]]
        outline = inputs[name].geometry.values if name != "points" else [shapely.box(-180, -90, 180, 90)]
        project(outline, name).boundary.plot(ax=ax, color="0.7", linewidth=0.4)
        draw(ax, shapely.from_wkb(e["geometry"]), fill, name, edge="white" if layout.startswith("tiles") else "black")
        ax.set_title(title)
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_axis_off()
    fig.suptitle(f"{name}, {layout}{note}")
    fig.tight_layout()
    fig.savefig(f"{out}/{file}.png", dpi=110)
    plt.close(fig)


two = [("today", "today"), ("new", "new: on the sphere")]
three = [("today", "today"), ("fixed", "today with the two bug fixes"), ("new", "new: on the sphere")]
for name in ("world", "polar", "across_180"):
    figure(name, "packing", two, f"{name}_packing")
    figure(name, "centroid", two, f"{name}_centroid")
    figure(name, "tiles", three, f"{name}_tiles")
    figure(name, "tiles_count", three, f"{name}_tiles_count")
figure("us", "tiles_premorph", three, "us_tiles_premorph")
figure("points", "tiles", three, "points_tiles")

# neighbor pairs that differ on the world, and on coarse boxes around the north pole
w = inputs["world"].reset_index(drop=True)
ea = w.to_crs("+proj=eqearth")
fig, axes = plt.subplots(1, 3, figsize=(15, 5))
for ax, (a, b) in zip(axes, [("Canada", "Greenland"), ("W. Sahara", "Algeria"), ("Russia", "North Korea")], strict=True):
    at = {"Canada": "+proj=laea +lat_0=79 +lon_0=-68", "W. Sahara": "+proj=laea +lat_0=26.5 +lon_0=-9", "Russia": "+proj=laea +lat_0=42.5 +lon_0=130.5"}[a]
    local = gpd.GeoSeries(shapely.segmentize(w.geometry.values, 0.25), crs=4326)
    near = local[w.name.isin([a, b])].to_crs(at)
    near.plot(ax=ax, color=["#8fb8de", "#f2b880"], edgecolor="black", linewidth=0.5)
    half = {"Canada": 400e3, "W. Sahara": 250e3, "Russia": 120e3}[a]
    ax.set_xlim(-half, half)
    ax.set_ylim(-half, half)
    verdict = "today: neighbors, new: not (32 km apart)" if a == "Canada" else "today: not neighbors, new: neighbors"
    ax.set_title(f"{a} and {b}\n{verdict}")
    ax.set_axis_off()
fig.suptitle("The three neighbor pairs of the world that differ (each drawn in an equal-area view centered on the place)")
fig.tight_layout()
fig.savefig(f"{out}/neighbors_world.png", dpi=110)
plt.close(fig)

boxes = [shapely.box(x, 62, x + 45, 76) for x in range(-180, 180, 45)] + [shapely.box(x, 76, x + 90, 90) for x in range(-180, 180, 90)]
coarse = gpd.GeoDataFrame(geometry=boxes, crs=4326)
shapes = read_shapes(coarse)[0]
plane = list(to_plane(coarse).geometry.values)
today = {(i, j) for i, j, _ in find_neighbor_pairs(plane)}
new = {(i, j) for i, j, _ in bordering_pairs(shapes)}
middle = np.array([lonlat(s.center)[0] for s in shapes])
P = gpd.GeoSeries(shapely.points(middle), crs=4326).to_crs(views["polar"])
# the edges as the sphere reads them: shortest paths between the corners
arcs = gpd.GeoSeries([shapely.Polygon(lonlat(s.edges[0])) for s in shapes], crs=4326).to_crs(views["polar"])
fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
arcs.plot(ax=axes[0], facecolor="#dddddd", edgecolor="black", linewidth=0.6, alpha=0.7)
axes[0].set_title("input outline: corners only,\nedges read as shortest paths (gaps)")
for ax, (title, pairs) in zip(axes[1:], [("today", today), ("new: on the sphere", new)], strict=True):
    arcs.boundary.plot(ax=ax, color="0.7", linewidth=0.5)
    for i, j in pairs:
        ax.plot([P.iloc[i].x, P.iloc[j].x], [P.iloc[i].y, P.iloc[j].y], color="crimson" if (i, j) in today - new else "black", linewidth=1.4)
    ax.plot(P.x, P.y, "o", color="black", markersize=4)
    ax.set_title(f"{title}: {len(pairs)} neighbor pairs")
for ax in axes:
    ax.set_aspect("equal")
    ax.set_axis_off()
fig.suptitle("Coarse boxes around the north pole: today also joins regions across the gaps (red)")
fig.tight_layout()
fig.savefig(f"{out}/neighbors_pole.png", dpi=110)
plt.close(fig)

# coast share of the US states
d = inputs["us"]
fig, axes = plt.subplots(1, 3, figsize=(16, 4.4))
project(d.geometry.values, "us").plot(ax=axes[0], facecolor="#dddddd", edgecolor="black", linewidth=0.4)
axes[0].set_title("input outline")
for ax, (title, key) in zip(axes[1:], [("today", "today"), ("new (same with the fix alone)", "new")], strict=True):
    share = pickle.load(open(f"coast_{key}.pkl", "rb"))
    s = gpd.GeoDataFrame({"share": share}, geometry=project(d.geometry.values, "us"))
    s.plot(ax=ax, column="share", cmap="Blues", vmin=0, vmax=1, edgecolor="black", linewidth=0.4, legend=ax is axes[2])
    ax.set_title(title)
for ax in axes:
    ax.set_aspect("equal")
    ax.set_axis_off()
fig.suptitle("Share of each state's outline that the tile layout takes for coast (dark = all coast)")
fig.tight_layout()
fig.savefig(f"{out}/coast_us.png", dpi=110)
