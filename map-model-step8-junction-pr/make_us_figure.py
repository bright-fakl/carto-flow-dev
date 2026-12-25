"""US states before and after the fix, with the borders that were counted as coast.

Run with the source trees of carto-flow without and with the change:  python make_us_figure.py BEFORE/src AFTER/src
"""

import io
import os
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

OUT = Path(__file__).resolve().parent
CRS = 5070
STRENGTHS = (0.3, 1.0)


def states():
    from carto_flow.data import load_us_states

    g = load_us_states()
    return g[~g["name"].isin(["Alaska", "Hawaii"])].reset_index(drop=True)


def lost_borders():
    """Segments shared before points are added to edges and no longer matched after it."""
    import carto_flow.compaction.mesh as mesh
    from carto_flow._map import read_polygons

    m = read_polygons(list(states().to_crs(CRS).geometry))
    real, mesh._split_t_junctions = mesh._split_t_junctions, lambda rings, pos, tol: rings
    pos, before = mesh.join_borders(m)
    mesh._split_t_junctions = real
    pos, after = mesh.join_borders(m)
    use0, use1 = mesh._edge_counts(before), mesh._edge_counts(after)
    lines = {}
    for (*_, a), (*_, b) in zip(before, after, strict=True):
        b = list(b)
        for u, v in zip(a, np.roll(a, -1), strict=True):
            edge = (min(u, v), max(u, v))
            chain = [b.index(u)]
            while b[chain[-1] % len(b)] != v:
                chain.append(chain[-1] + 1)
            parts = [(b[i % len(b)], b[j % len(b)]) for i, j in zip(chain, chain[1:], strict=False)]
            if use0[edge] > 1 and any(use1[(min(p), max(p))] < 2 for p in map(list, parts)):
                lines[edge] = shapely.LineString([pos[u], pos[v]])
    return list(lines.values())


def compute(out):
    from carto_flow import compact_coverage

    for s in STRENGTHS:
        compact_coverage(states(), s).to_geodataframe().to_file(f"{out}/{s}.geojson", driver="GeoJSON")
    gpd.GeoDataFrame(geometry=lost_borders(), crs=CRS).to_file(f"{out}/lost.geojson", driver="GeoJSON")


def main(before, after):
    import tempfile

    data = {}
    with tempfile.TemporaryDirectory() as tmp:
        for label, src in (("before", before), ("after", after)):
            out = Path(tmp) / label
            out.mkdir()
            env = {**os.environ, "PYTHONPATH": src}
            subprocess.run([sys.executable, __file__, "--compute", str(out)], env=env, check=True)
            data[label] = {p.stem: gpd.read_file(p).to_crs(CRS) for p in out.glob("*.geojson") if p.stat().st_size > 100}
    lost = data["before"]["lost"]
    base = data["before"][str(STRENGTHS[0])]  # names and order of the rows
    inp = states().to_crs(CRS)
    fig, axes = plt.subplots(len(STRENGTHS), 3, figsize=(19, 8.5), constrained_layout=True)
    for row, s in zip(axes, STRENGTHS, strict=True):
        old, new = data["before"][str(s)], data["after"][str(s)]
        diff = shapely.area(shapely.symmetric_difference(old.geometry.values, new.geometry.values)) / old.area
        print(s, "median", np.median(diff).round(4), "max", diff.max().round(3), base["name"][int(np.argmax(diff))])
        inp.plot(ax=row[0], color="#eee", edgecolor="k", lw=0.5)
        lost.plot(ax=row[0], color="red", lw=4)
        row[0].set_title("input; red: borders counted as coast before the fix")
        for ax, result, title in ((row[1], old, "before"), (row[2], new, "after")):
            result.plot(ax=ax, color="#9ecae1", edgecolor="#08306b", lw=0.6)
            inp.boundary.plot(ax=ax, color="k", lw=0.4, alpha=0.6)
            ax.set_title(f"{title}, strength {s} (thin black: input)")
        for ax in row:
            ax.set_axis_off()
    fig.savefig(OUT / "us_states.png", dpi=90)


if __name__ == "__main__":
    if sys.argv[1] == "--compute":
        compute(sys.argv[2])
    else:
        main(*sys.argv[1:3])
