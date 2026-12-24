"""Draw the edges of maps read from projected input onto the sphere, in longitude and latitude.

Run once with PYTHONPATH on the source before the change and once after it:
``python figure.py read before.pkl``, ``python figure.py read after.pkl``, then
``python figure.py draw before.pkl after.pkl figure.png``.
"""

import pickle
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from shapely.geometry import box

from carto_flow._map import SPHERE, read
from carto_flow._map import sphere as surface
from carto_flow.data import load_world
from carto_flow.geo_utils import equal_area_crs

COLUMNS = ["input (longitude/latitude)", "projected input, before", "projected input, after"]


def segments(m):
    """The edges of the rings in longitude and latitude, without those that cross longitude 180."""
    lonlat = surface.to_lonlat(m.points)
    out = []
    for start, end in zip(m.ring_offsets[:-1], m.ring_offsets[1:], strict=True):
        ring = m.ring_vertices[start:end]
        out.append(np.stack([lonlat[ring], lonlat[np.roll(ring, -1)]], axis=1))
    out = np.concatenate(out)
    return out[np.abs(out[:, 0, 0] - out[:, 1, 0]) < 180]


def inputs():
    pair = gpd.GeoDataFrame(geometry=[box(170, -10, 180, 10), box(-180, -10, -170, 10)], crs="EPSG:4326")
    return {"two boxes": pair.set_geometry(pair.segmentize(1.0)), "world": load_world().to_crs("EPSG:4326")}


def measure(path):
    out = {}
    for name, frame in inputs().items():
        for label, data in (("input", frame), ("projected", frame.to_crs(equal_area_crs()))):
            m = read(data, SPHERE)
            total = m.areas().sum() * 6371007.18**2 / 1e12
            out[name, label] = (segments(m), total, len(m.points))
    with open(path, "wb") as file:
        pickle.dump(out, file)


def draw(before, after, path):
    with open(before, "rb") as a, open(after, "rb") as b:
        old, new = pickle.load(a), pickle.load(b)  # noqa: S301
    fig, axes = plt.subplots(2, 3, figsize=(15, 6), layout="constrained")
    for row, name in zip(axes, inputs(), strict=True):
        panels = (old[name, "input"], old[name, "projected"], new[name, "projected"])
        for ax, title, (lines, total, points) in zip(row, COLUMNS, panels, strict=True):
            ax.add_collection(LineCollection(lines, linewidths=0.4, colors="black"))
            ax.set(xlim=(-182, 182), ylim=(-92, 92), aspect="equal", xticks=[], yticks=[])
            ax.set_title(f"{name}, {title}\ntotal {total:.2f} million km², {points:,} points", fontsize=9)
    fig.savefig(path, dpi=130)


if __name__ == "__main__":
    if sys.argv[1] == "read":
        measure(sys.argv[2])
    else:
        draw(*sys.argv[2:])
