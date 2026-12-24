"""Figures of the report: input, before (PR 442) and after (obstacles). Run once with each branch on PYTHONPATH:

    python figures.py before
    python figures.py after      # also writes the figures
"""
import io
import contextlib
import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import box

import carto_flow.data as data
from carto_flow import compact_coverage

warnings.filterwarnings("ignore")
world = data.load_world()
names = list(world.name)


def strait_input():
    g = gpd.GeoDataFrame(
        geometry=[box(0, 0, 10, 4), box(0, 4, 10, 8), box(10 + 1 / 111.32, 0, 13, 8)], crs="EPSG:4326"
    )
    return g.set_geometry(g.segmentize(1.0))


with contextlib.redirect_stdout(io.StringIO()):
    out = {s: list(compact_coverage(world, s, projection="sphere").geometries.geometry) for s in (0.3, 0.8)}
    out["strait"] = list(compact_coverage(strait_input(), 0.8, projection="sphere").geometries.geometry)
pickle.dump(out, open(f"{sys.argv[1]}.pkl", "wb"))
if sys.argv[1] != "after":
    sys.exit()

before = pickle.load(open("before.pkl", "rb"))
colors = {
    "Canada": "#9ecae1",
    "United States of America": "#fdae6b",
    "Japan": "#a1d99b",
    "Paraguay": "#bcbddc",
    "Bolivia": "#fdd0a2",
    "Uruguay": "#c7e9c0",
}


def panel(ax, geometries, outline, view, aspect, title):
    x0, x1, y0, y1 = view
    window = box(x0, y0, x1, y1)
    parts, row = shapely.get_parts(np.array(geometries, dtype=object), return_index=True)
    selected = shapely.intersects(parts, window)
    for part, i in zip(parts[selected], row[selected]):
        gpd.GeoSeries([part]).plot(
            ax=ax, color=colors.get(names[i] if len(geometries) > 3 else "", "#d9d9d9"), edgecolor="#333333", lw=0.6
        )
    for part in shapely.get_parts(np.array(outline, dtype=object)):
        if part.intersects(window):
            ax.plot(*part.exterior.xy, color="#1f4ea8", lw=0.7, ls=(0, (4, 2)))
    q = parts[selected]
    i, j = shapely.STRtree(q).query(q, predicate="intersects")
    i, j = i[i < j], j[i < j]
    overlap = shapely.intersection(q[i], q[j])
    overlap = overlap[shapely.area(overlap) > 1e-4]
    if len(overlap):
        gpd.GeoSeries(overlap).plot(ax=ax, color="red")
    ax.set_xlim(x0, x1)
    ax.set_ylim(y0, y1)
    ax.set_aspect(aspect)
    ax.set_title(title, fontsize=10)


def figure(name, rows, key_of):
    fig, axes = plt.subplots(len(rows), 3, figsize=(16, 5.2 * len(rows)), squeeze=False)
    for axis, (label, view, aspect, key) in zip(axes, rows):
        source = list(world.geometry) if key != "strait" else list(strait_input().geometry)
        for ax, (title, g) in zip(
            axis, [("input", source), ("before (PR 442)", before[key]), ("after", out[key])]
        ):
            panel(ax, g, source, view, aspect, f"{label}: {title}")
    fig.tight_layout()
    fig.savefig(name, dpi=100)


places = [
    ("Vancouver Island", (-127, -121.5, 47.3, 50.5), 1.5),
    ("Japan", (128, 142, 30, 38), 1.22),
    ("South America", (-82, -34, -57, 13), 1.05),
]
figure("places-0.3.png", [(*p, 0.3) for p in places], None)
figure("places-0.8.png", [(*p, 0.8) for p in places], None)
figure("strait.png", [("1 km strait, strength 0.8", (-0.8, 14.0, -1.2, 9.2), 1.0, "strait")], None)
