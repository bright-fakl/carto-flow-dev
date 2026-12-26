"""Figures of this page: compaction before and after, with the input beside.

Run three times:
    uv run python make_figures.py compute main      # in a checkout of the base branch
    uv run python make_figures.py compute branch    # in a checkout of the pull request branch
    uv run python make_figures.py plot              # writes the PNGs next to this file
The computed results are kept in a temporary directory between the runs.
"""

import pickle
import sys
import tempfile
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath
from shapely.geometry import Polygon
from shapely.ops import nearest_points

from carto_flow import compact_coverage
from carto_flow.data import load_us_census, load_world

OUT = Path(__file__).parent
CACHE = Path(tempfile.gettempdir()) / "compaction_almost_touching"


def cases():
    strong = dict(strength=1.0, coast_weight=0.0)
    a, b = (0, 0), (1e-3, -4e-4)
    short = [
        Polygon([a, b, (100, 0), (100, 100), (0, 100)]),
        Polygon([(-100, 0), (-100, 100), (0, 100), a, b]),
        Polygon([(-100, -100), (-100, 0), b, a, (100, 0), (100, -100)]),
    ]
    return {
        "states": lambda: (load_us_census("state"), strong),
        "districts": lambda: (load_us_census(level="congressional_district"), strong),
        "world": lambda: (load_world().query("continent != 'Antarctica'").to_crs("EPSG:8857"), {}),
        "short_border": lambda: (gpd.GeoDataFrame(geometry=short), dict(projection=None, strength=0.3)),
    }


def compute(tag):
    CACHE.mkdir(exist_ok=True)
    for name, case in cases().items():
        data, options = case()
        source = data.to_geodataframe() if hasattr(data, "to_geodataframe") else data
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = compact_coverage(data, **options).to_geodataframe()
        arrays = [np.asarray(g.geometry.values, dtype=object) for g in (source, result)]
        with open(CACHE / f"{tag}_{name}.pkl", "wb") as file:
            pickle.dump(arrays, file)


def overlaps(geoms):
    parts = shapely.get_parts(shapely.make_valid(np.asarray(geoms, dtype=object)))
    parts = parts[shapely.area(parts) > 0]
    i, j = shapely.STRtree(parts).query(parts, predicate="intersects")
    shared = shapely.intersection(parts[i[i < j]], parts[j[i < j]])
    return [p for g in shared for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > 0]


def draw(ax, geoms, title, window, red=False, width=0.9):
    for row, geometry in enumerate(geoms):
        for part in shapely.get_parts(geometry):
            rings = [part.exterior, *part.interiors]
            path = MPath.make_compound_path(*[MPath(np.asarray(r.coords)[:, :2], closed=True) for r in rings])
            ax.add_patch(PathPatch(path, facecolor=plt.cm.tab20((2 * row + 1) % 20), alpha=0.55, edgecolor="none"))
            ax.add_patch(PathPatch(path, facecolor="none", edgecolor="k", lw=width))
    if red:
        for part in overlaps(geoms):
            path = MPath(np.asarray(part.exterior.coords)[:, :2], closed=True)
            ax.add_patch(PathPatch(path, facecolor="red", edgecolor="red", lw=1.2))
    ax.set_xlim(window[0], window[1])
    ax.set_ylim(window[2], window[3])
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=10)
    ax.set_xticks([])
    ax.set_yticks([])


def bounds(geoms, pad):
    x0, y0, x1, y1 = shapely.union_all(shapely.make_valid(np.asarray(geoms, dtype=object))).bounds
    d = pad * max(x1 - x0, y1 - y0)
    return x0 - d, x1 + d, y0 - d, y1 + d


def plot():
    def load(tag, name):
        with open(CACHE / f"{tag}_{name}.pkl", "rb") as file:
            return pickle.load(file)

    def panels(name):
        source, main = load("main", name)
        return [("input", source), ("main: result", main), ("branch: result", load("branch", name)[1])]

    # New Jersey and Delaware, centered on the point where they meet Pennsylvania
    codes = list(load_us_census("state")["State Abbreviation"])
    pa, nj, de = (codes.index(c) for c in ("PA", "NJ", "DE"))
    states = panels("states")
    biggest = max(overlaps(states[1][1]), key=lambda p: p.area)
    x0, y0, x1, y1 = biggest.bounds
    half = 1.3 * max(x1 - x0, y1 - y0)
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.4))
    for ax, (title, geoms) in zip(axes, states):
        c = nearest_points(shapely.intersection(geoms[de], shapely.buffer(geoms[pa], 300)), geoms[nj])[0]
        draw(ax, geoms, title, (c.x - half, c.x + half, c.y - half, c.y + half), red=True)
    fig.tight_layout()
    fig.savefig(OUT / "nj_de_overlap.png", dpi=120)
    plt.close(fig)

    row = panels("short_border")
    window = bounds([g for _, geoms in row for g in geoms], 0.03)
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 4.4))
    for ax, (title, geoms) in zip(axes, row):
        draw(ax, geoms, title, window)
    fig.tight_layout()
    fig.savefig(OUT / "short_border.png", dpi=120)
    plt.close(fig)

    for name, file_name in [
        ("states", "map_states_plane_strong"),
        ("world", "map_world_plane"),
        ("districts", "map_districts_plane_strong"),
    ]:
        column = panels(name)
        window = bounds([g for _, geoms in column[1:] for g in geoms], 0.01)
        ratio = (window[3] - window[2]) / (window[1] - window[0])
        fig, axes = plt.subplots(3, 1, figsize=(10, 30 * ratio + 1.2))
        for ax, (title, geoms) in zip(axes, column):
            draw(ax, geoms, title.split(":")[0], window, width=0.3)
        fig.tight_layout()
        fig.savefig(OUT / f"{file_name}.png", dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    compute(sys.argv[2]) if sys.argv[1] == "compute" else plot()
