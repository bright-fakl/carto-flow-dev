"""Partly overlapping borders, within and beyond the joining distance, with the width stretched.

Run with the source trees of current main and of the prototype:  python make_partial.py MAIN/src PROTOTYPE/src
"""

import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon
warnings.simplefilter("ignore")
L, TOL = 1000.0, 1.0   # two regions of 1000 x 1000, joining distance 1

def case(kind, d):
    ys = [200, 400, 600, 800]
    a_pts = [(L, y) for y in ys]; b_pts = [(L, y) for y in ys]
    if kind == "whole border pushed in":
        a = [(0, 0), (L, 0), *a_pts, (L, L), (0, L)]
        b = [(L - d, 0), (2 * L, 0), (2 * L, L), (L - d, L), *[(L - d, y) for y in ys[::-1]]]
        return a, b
    if kind == "middle pushed in, ends exact":
        b_pts = [(L - d, y) for y in ys]
    if kind == "crossing zigzag":
        b_pts = [(L - d * (-1) ** i, y) for i, y in enumerate(ys)]
    if kind == "different vertices, one poking in":
        a_pts = [(L, 300), (L, 700)]; b_pts = [(L - d, 500)]
    a = [(0, 0), (L, 0), *a_pts, (L, L), (0, L)]
    b = [(L, 0), (2 * L, 0), (2 * L, L), (L, L), *b_pts[::-1]]
    return a, b

def measure(a, b):
    from carto_flow._map import read_polygons
    import carto_flow.compaction.mesh as M
    m = read_polygons([Polygon(a), Polygon(b)])
    ext = 2 * L + 10
    if hasattr(M, "_split_t_junctions"):
        pos, rings = M.join_borders(m, snap_rel=TOL / ext)
    else:
        from carto_flow._map.join import join
        j = join(m, TOL)
        pos = j.points
        rings = [(int(j.ring_region[r]), 0, j.ring_vertices[j.ring_offsets[r]:j.ring_offsets[r + 1]]) for r in range(len(j.ring_offsets) - 1)]
    use = M._edge_counts(rings)
    shared = sum(np.linalg.norm(pos[u] - pos[v]) for (u, v), n in use.items() if n == 2)
    polys = [Polygon(pos[ids]) for *_, ids in rings]
    over = polys[0].intersection(polys[1]).area if all(p.is_valid for p in polys) else float("nan")
    return [pos[ids].tolist() for *_, ids in rings]

KINDS = ("whole border pushed in", "middle pushed in, ends exact", "crossing zigzag", "different vertices, one poking in")
OFFSETS = (0.9, 3.0)


def main(main_src, proto_src):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    results = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, src in enumerate((main_src, proto_src)):
            out = f"{tmp}/{i}.json"
            subprocess.run([sys.executable, __file__, "--compute", out], env={**os.environ, "PYTHONPATH": src}, check=True)
            results.append(json.loads(Path(out).read_text()))
    fig, axes = plt.subplots(len(KINDS) * len(OFFSETS), 3, figsize=(11, 20), constrained_layout=True)
    for row, (kind, d) in enumerate((k, d) for d in OFFSETS for k in KINDS):
        shapes = (case(kind, d), results[0][row], results[1][row])
        for ax, rings, title in zip(axes[row], shapes, ("input", "main", "prototype"), strict=True):
            for ring, color in zip(rings, ("#2166ac", "#d6604d"), strict=True):
                x, y = zip(*ring, ring[0])
                ax.fill(x, y, color=color, alpha=0.45)
                ax.plot(x, y, color=color, lw=1.5, marker="o", ms=4)
            ax.set_xlim(L - 6, L + 6)
            ax.set_ylim(-20, L + 20)
            ax.set_yticks([])
            ax.set_xticks([L - 3, L, L + 3], ["-3", "0", "+3"])
            ax.set_title(f"{title}: {kind}, {d} x distance" if title == "input" else title, fontsize=9)
    fig.suptitle("Width stretched: purple is overlap, white is a gap. Joining distance 1; regions 1000 wide.")
    fig.savefig(Path(__file__).resolve().parent / "partial.png", dpi=90)


if __name__ == "__main__":
    if sys.argv[1] == "--compute":
        cases = [measure(*case(k, d)) for d in OFFSETS for k in KINDS]
        Path(sys.argv[2]).write_text(json.dumps(cases))
    else:
        main(*sys.argv[1:3])
