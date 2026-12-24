"""Before and after the two fixes: run.py once on each version (today.pkl, committed.pkl), coastfig.py and morph.py
likewise (coast_today.pkl, coast_fix.pkl, m_old.pkl, m_fix.pkl). Usage: python fig440.py OUT_DIR
"""

import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import shapely

from run import us, world

warnings.simplefilter("ignore")
out = sys.argv[1]
US, WORLD = "+proj=laea +lat_0=40 +lon_0=-97", "+proj=eqearth"
data = {"us": us(), "world": world()}
cmap = plt.get_cmap("hsv")


def load(name):
    with open(name, "rb") as f:
        return pickle.load(f)


def colors(name):
    rank = np.argsort(np.argsort([p.centroid.x for p in data[name].geometry]))
    return np.array([cmap((r * 0.381966) % 1.0) for r in rank])


def project(geometries, crs):
    return gpd.GeoSeries(shapely.segmentize(np.asarray(geometries, dtype=object), 1.0), crs=4326).to_crs(crs)


def finish(fig, axes, title, file):
    for ax in axes:
        ax.set_aspect("equal")
        ax.set_axis_off()
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(f"{out}/{file}.png", dpi=110)
    plt.close(fig)


def panels(name, pictures, title, file, crs, white=False):
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))
    project(data[name].geometry.values, crs).plot(ax=axes[0], color=colors(name), edgecolor="black", linewidth=0.3)
    axes[0].set_title("input outline")
    for ax, (label, geometry, fill) in zip(axes[1:], pictures, strict=True):
        project(data[name].geometry.values, crs).boundary.plot(ax=ax, color="0.7", linewidth=0.4)
        project(geometry, crs).plot(ax=ax, color=fill, edgecolor="white" if white else "black", linewidth=0.3)
        ax.set_title(label)
    finish(fig, axes, title, file)


before, after = load("today.pkl"), load("committed.pkl")
for name, layout, crs in (("world", "tiles", WORLD), ("world", "tiles_count", WORLD), ("us", "tiles_premorph", US)):
    pictures = [
        (label, shapely.from_wkb(r[name, layout]["geometry"]), colors(name)[r[name, layout]["owner"]])
        for label, r in (("before", before), ("after", after))
    ]
    panels(name, pictures, f"{name}, {layout}", f"fix_{name}_{layout}", crs, white=True)

# the shapes that the pre-morph hands to the assignment of tiles
order = None
pictures = []
for label, file in (("before: flat flow cartogram", "m_old.pkl"), ("after: flow cartogram on the sphere", "m_fix.pkl")):
    m = load(file)
    shapes = shapely.from_wkb(m["wkb"])
    pictures.append((label, shapes, "#8fb8de"))
panels("us", pictures, "Shapes after the pre-morph, over the input outline", "fix_premorph_shapes", US)

fig, axes = plt.subplots(1, 3, figsize=(16, 4.4))
project(data["us"].geometry.values, US).plot(ax=axes[0], facecolor="#dddddd", edgecolor="black", linewidth=0.4)
axes[0].set_title("input outline")
for ax, (label, file) in zip(axes[1:], (("before", "coast_today.pkl"), ("after", "coast_fix.pkl")), strict=True):
    s = gpd.GeoDataFrame({"share": load(file)}, geometry=project(data["us"].geometry.values, US))
    s.plot(ax=ax, column="share", cmap="Blues", vmin=0, vmax=1, edgecolor="black", linewidth=0.4, legend=ax is axes[2])
    ax.set_title(label)
finish(fig, axes, "Share of each state's outline that the tile layout takes for coast (dark = all coast)", "fix_coast_us")
