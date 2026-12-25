"""Zoom on the island of the minimal example: what a following step reads from a compaction, before and after.

Run with the source trees of carto-flow without and with the change:  python make_zoom.py BEFORE/src AFTER/src
"""

import os
import pickle
import subprocess
import sys
import tempfile
from pathlib import Path

import shapely
from shapely.geometry import MultiPolygon, box

OUT = Path(__file__).resolve().parent
MAINLAND = shapely.segmentize(box(0, 0, 10, 10).difference(box(5.13, 9.9, 5.23, 10)), 0.5)
ISLAND = box(5.16, 9.93, 5.20, 9.97)


def compute(out):
    import warnings

    import geopandas as gpd

    from carto_flow import compact_coverage
    from carto_flow._map import view

    warnings.simplefilter("ignore")
    region = gpd.GeoDataFrame(geometry=[MultiPolygon([MAINLAND, ISLAND])], crs="EPSG:4326")
    result = compact_coverage(region, projection="sphere")
    with open(out, "wb") as f:
        pickle.dump((result.geometries.iloc[0], view(result._map)[0]), f)


def main(before, after):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    data = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, src in enumerate((before, after)):
            out = f"{tmp}/{i}.pkl"
            subprocess.run([sys.executable, __file__, "--compute", out], env={**os.environ, "PYTHONPATH": src}, check=True)
            with open(out, "rb") as f:
                data.append(pickle.load(f))
    (table, old), (_, new) = data
    print("before valid", old.is_valid, len(shapely.get_parts(old)), "after valid", new.is_valid, len(shapely.get_parts(new)))
    panels = (
        ("input: mainland with a notch, island inside it", MultiPolygon([MAINLAND, ISLAND])),
        ("result table (the same before and after)", table),
        ("passed on, before the fix", old),
        ("passed on, after the fix", new),
    )
    fig, axes = plt.subplots(1, 4, figsize=(18, 5), constrained_layout=True)
    for ax, (title, shape) in zip(axes, panels, strict=True):
        for part in shapely.get_parts(shape):
            ax.fill(*part.exterior.xy, color="#9ecae1", alpha=0.6)
            ax.plot(*part.exterior.xy, color="#08306b", lw=1.5)
            for hole in part.interiors:
                ax.fill(*hole.xy, color="white")
                ax.plot(*hole.xy, color="#08306b", lw=1.5)
        if "before the fix" in title:
            ax.plot(*ISLAND.exterior.xy, color="red", lw=2.5, label="island left inside the mainland")
            ax.legend(loc="lower center")
        ax.set_title(title)
        ax.set_xlim(4.95, 5.4)
        ax.set_ylim(9.75, 10.12)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
    fig.suptitle("Zoom on the island (degrees; the whole region is 10 by 10)")
    fig.savefig(OUT / "zoom.png", dpi=100)


if __name__ == "__main__":
    if sys.argv[1] == "--compute":
        compute(sys.argv[2])
    else:
        main(*sys.argv[1:3])
