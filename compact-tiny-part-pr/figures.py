"""Run once with PYTHONPATH on the source of main and once on the branch, then draw:

    python figures.py run before.pkl ; python figures.py run after.pkl ; python figures.py plot before.pkl after.pkl
"""

import pickle
import sys
import warnings

import geopandas as gpd
import matplotlib.pyplot as plt
import shapely
from shapely.geometry import MultiPolygon, Polygon, box

from carto_flow import compact_coverage

S = 1_000_000.0


def plane(speck):
    s = speck or 1.4
    first = box(0, 0, S, S)
    if speck:
        first = MultiPolygon([first, Polygon([(S, 0), (S + s, 0), (S + s / 2, -s)])])
    second = Polygon([(S, 0), (S + s, 0), (2 * S, 0), (2 * S, S), (S, S)])
    third = Polygon([(0, S), (S, S), (2 * S, S), (2 * S, 2 * S), (0, 2 * S)])
    return gpd.GeoDataFrame(geometry=[first, second, third], crs="EPSG:6933")


def thin_strip(width):
    """A region that is a thin strip between the two squares."""
    return gpd.GeoDataFrame(
        geometry=[
            box(0, 0, S, S),
            box(S + width, 0, 2 * S + width, S),
            Polygon([(0, S), (S, S), (S + width, S), (2 * S + width, S), (2 * S + width, 2 * S), (0, 2 * S)]),
            Polygon([(S, 0), (S + width, 0), (S + width, S), (S, S)]),
        ],
        crs="EPSG:6933",
    )


CASES = {
    "no triangle": plane(None),
    "triangle 1.4 m": plane(1.4),
    "triangle 10 m": plane(10),
    "triangle 100 m": plane(100),
    "strip 100 m (not fixed)": thin_strip(100),
}


def moved(result, source):
    def largest(g):
        return max(shapely.get_parts(g), key=lambda p: p.area)

    a, b = largest(result.geometry.iloc[0]), largest(source.geometry.iloc[0])
    return 100 * a.symmetric_difference(b).area / b.area


if sys.argv[1] == "run":
    out = {}
    for name, source in CASES.items():
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            out[name] = compact_coverage(source, strength=0.8).to_geodataframe()
    with open(sys.argv[2], "wb") as file:
        pickle.dump(out, file)
else:
    runs = []
    for path in sys.argv[2:4]:
        with open(path, "rb") as file:
            runs.append(pickle.load(file))
    figure, axes = plt.subplots(len(CASES), 3, figsize=(10, 3.2 * len(CASES)))
    for row, (name, source) in zip(axes, CASES.items(), strict=True):
        for ax, frame, title in zip(row, [source, runs[0][name], runs[1][name]], ["input", "main", "branch"], strict=True):
            frame.plot(ax=ax, color=["#f2c4a0", "#b5d0e8", "#c8e0b4", "#444444"][: len(frame)], edgecolor="black")
            if title != "input":
                source.boundary.plot(ax=ax, color="#1f4fd8", linestyle="--", linewidth=0.8)
                title += f"\n{moved(frame, source):.1f} % of the first region moved"
            ax.set_title(f"{name}, {title}", fontsize=9)
            ax.set_axis_off()
    figure.tight_layout()
    figure.savefig("comparison.png", dpi=110)
