"""``python make_figures.py sphere_field.pkl``: the maps of ``sphere_field.py`` in longitude and latitude."""

import pickle
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_us_census, load_world
from carto_flow.flow_cartogram.sphere import RADIUS

HERE = Path(__file__).resolve().parent
runs = pickle.load(open(sys.argv[1], "rb"))


def lonlat(part):
    xy = shapely.get_coordinates(part.exterior)
    return np.degrees(xy[:, 0] / RADIUS), np.degrees(np.arcsin(np.clip(xy[:, 1] / RADIUS, -1, 1)))


def draw(filename, keys, titles, extents, names, colors, sizes):
    gdf = load_world() if "world" in keys[1] else load_us_census()
    column = next(c for c in gdf.columns if c.lower() in ("name", "state name", "state_name", names))
    labels = list(gdf[column])
    fig, axes = plt.subplots(len(extents), len(keys), figsize=sizes, squeeze=False)
    for column_, (key, title) in enumerate(zip(keys, titles)):
        shapes = runs[keys[1]]["inputs"] if key == "input" else runs[key]["result"]
        for row, extent in enumerate(extents):
            ax = axes[row, column_]
            for i, (name, g) in enumerate(zip(labels, shapes)):
                for part in shapely.get_parts(g):
                    x, y = lonlat(part)
                    for turn in (-360, 0, 360):
                        color = colors.get(name, plt.cm.Pastel1(i % 9) if not colors else "#ccc")
                        ax.fill(x + turn, y, color=color, ec="#333", lw=0.3)
            ax.set_xlim(extent[:2])
            ax.set_ylim(extent[2:])
            ax.set_aspect("equal")
            ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / filename, dpi=110)
    plt.close(fig)


titles = ["input", "plain sphere morph", "with the new field", "field at twice the rate (prototype)"]
draw("world.png", ["input", "world:512:none:1", "world:512:flow:1", "world:512:flow:2"], titles,
     [(-180, 180, -90, 90), (140, 240, 40, 82)], "name",
     {"Russia": "#17becf", "United States of America": "#2ca02c", "Canada": "#bcbd22", "Greenland": "#e377c2",
      "Australia": "#ff7f0e", "Brazil": "#9467bd", "India": "#d62728", "China": "#8c564b"}, (20, 9))
draw("us.png", ["input", "us:256:none:1", "us:256:flow:1", "us:256:flow:2"], titles,
     [(-180, -60, 15, 75)], "name", {}, (20, 3.6))
