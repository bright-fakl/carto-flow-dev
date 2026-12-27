"""Before and after figures of how the Voronoi cartogram on the sphere reads long edges.

Run once in a carto-flow checkout of the base commit and once in a checkout of the branch, then draw:

    uv run python make_figures.py before
    uv run python make_figures.py after
    uv run python make_figures.py plot

The first two write the cells to before.pkl and after.pkl in the current directory; the last writes the PNGs next to
this file.
"""

import pickle
import sys
import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib
import numpy as np
import shapely
from shapely.geometry import box

from carto_flow.data import load_us_states, load_world
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def boxes():
    return gpd.GeoDataFrame({"v": [1.0, 1.0]}, geometry=[box(-130, 30, -100, 49), box(-100, 30, -70, 49)], crs=4326)


def cases():
    segmented = boxes().set_geometry(shapely.segmentize(boxes().geometry.values, 1.0), crs=4326)
    world = load_world()
    coarse = world.set_geometry(shapely.make_valid(shapely.coverage_simplify(world.geometry.values, 2.0)))
    states = load_us_states()
    states = states[~states["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True)
    yield "regions", boxes(), {"weights": "v"}
    yield "boundary", segmented, {"boundary": box(-130, 30, -70, 49)}
    pair = coarse[coarse["name"].isin(["United States of America", "Mexico"])]
    yield "countries", pair, {}
    yield "states", states, {}


def compute(label):
    out = {}
    for name, gdf, keywords in cases():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = create_voronoi_cartogram(gdf, projection="sphere", **keywords)
        given = [keywords["boundary"]] if "boundary" in keywords else list(gdf.geometry)
        out[name] = (given, list(result.cells))
    Path(f"{label}.pkl").write_bytes(pickle.dumps(out))


def rings(ax, geometries, fill=False, **keywords):
    for i, geometry in enumerate(geometries):
        for part in shapely.get_parts(geometry):
            x, y = part.exterior.xy
            if fill:
                ax.fill(x, y, color=plt.cm.tab20(i % 20), alpha=0.45, lw=0)
            ax.plot(x, y, **keywords)


def plot():
    before = pickle.loads(Path("before.pkl").read_bytes())
    after = pickle.loads(Path("after.pkl").read_bytes())
    pages = [
        ("regions", "regions.png", [("whole", (-133, -67), (27, 53)), ("top edge", (-132, -98), (48, 50.6))], (13, 6.5)),
        ("boundary", "boundary.png", [("whole", (-133, -67), (27, 56))], (13, 3.8)),
        (
            "countries",
            "simplified-countries.png",
            [("whole", (-128, -64), (14, 52)), ("49th parallel", (-126, -92), (46, 51))],
            (14, 7),
        ),
        (
            "states",
            "us-states.png",
            [("whole", (-126, -66), (24, 51))],
            (15, 3.8),
        ),
    ]
    for name, filename, windows, size in pages:
        given = before[name][0]
        fig, axes = plt.subplots(len(windows), 3, figsize=size, squeeze=False, layout="constrained")
        for row, (label, xlim, ylim) in zip(axes, windows, strict=True):
            for ax, title, data in zip(row, ["input, as given", "main", "this branch"], [None, before, after]):
                if data is None:
                    rings(ax, given, True, color="black", lw=1)
                else:
                    rings(ax, data[name][1], True, color="black", lw=0.6)
                    rings(ax, given, color="crimson", lw=0.8, ls="--")
                ax.set_xlim(*xlim)
                ax.set_ylim(*ylim)
                ax.set_title(f"{title}: {label}", fontsize=10)
        fig.suptitle("Red dashed: the input outline drawn with straight lines in longitude and latitude", fontsize=10)
        fig.savefig(Path(__file__).parent / filename, dpi=130)
        plt.close(fig)


if __name__ == "__main__":
    plot() if sys.argv[1] == "plot" else compute(sys.argv[1])
