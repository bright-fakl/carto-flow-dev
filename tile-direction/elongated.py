"""Layouts on rectangles of growing aspect ratio (equal tile area).

uv run python elongated.py
"""
import warnings
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tile-quality"))
sys.path.insert(0, str(HERE.parent / "tile-layout-pr"))
import compare as C  # noqa: E402
import direction as D  # noqa: E402
import harness as H  # noqa: E402

from carto_flow.symbol_cartogram import TileLayout  # noqa: E402
from carto_flow.symbol_cartogram.tiling import QuadrilateralTiling  # noqa: E402

warnings.filterwarnings("ignore")
cases = ["states", "europe", "co:South Carolina"]
ratios = [1.0, 2.0, 4.0]
if "--area-unit" in sys.argv:  # distances in units of the square root of the tile area instead of the short side
    import carto_flow.symbol_cartogram.layouts.tiles._single as S

    original = S.assign_single

    def by_area(geometries, working, part, centers, nbrs, polygons, step):
        return original(geometries, working, part, centers, nbrs, polygons, float(np.sqrt(polygons[0].area)))

    S.assign_single = by_area
fig, axes = plt.subplots(len(cases), len(ratios), figsize=(6 * len(ratios), 4.5 * len(cases)))
for j, ratio in enumerate(ratios):
    tiling = QuadrilateralTiling.rectangle(aspect_ratio=ratio)
    total = dict(pairs=0, kept=0, false=0, lone=0, stray=0, land_holes=0)
    disp, angle, flat, tall = [], [], [], []
    for i, name in enumerate(cases):
        data, pos, p = D.inputs(name)
        got, tr, _, _ = H.run(data, TileLayout(tiling=tiling))
        m = H.measure(data, got, tr)
        for k in total:
            total[k] += m[k]
        c = np.asarray(tr.centers)
        tile = np.empty(len(pos), int)
        tile[got[got >= 0]] = np.flatnonzero(got >= 0)
        unit = np.sqrt(tr.polygons[0].area)
        moved = c[tile] - pos
        moved -= moved.mean(0)
        disp += list(np.linalg.norm(moved, axis=1) / unit)
        a, b = tile[p[:, 0]], tile[p[:, 1]]
        touch = np.asarray(tr.adjacency.tocsr()[a, b]).ravel().astype(bool)
        true, off = pos[p[:, 1]] - pos[p[:, 0]], c[b] - c[a]
        cos = (true * off).sum(1) / np.linalg.norm(true, axis=1) / np.linalg.norm(off, axis=1)
        angle += list(np.degrees(np.arccos(np.clip(cos, -1, 1)))[touch])
        sideways = np.abs(true[:, 0]) > np.abs(true[:, 1])
        flat += list(touch[sideways])
        tall += list(touch[~sideways])
        used = c[got >= 0]
        w0, w1 = np.ptp(pos, axis=0), np.ptp(used, axis=0)
        ax = axes[i, j]
        col = C.colors(pos)
        for t in np.flatnonzero(got >= 0):
            ax.add_patch(MP(np.asarray(tr.polygons[t].exterior.coords), fc=col[got[t]], ec="white", lw=0.5))
        ax.autoscale_view()
        ax.set_aspect("equal")
        ax.axis("off")
        shape = tr.polygons[0].bounds
        ax.set_title(f"{name}, tile {shape[2] - shape[0]:.0f} x {shape[3] - shape[1]:.0f}; width/height {w1[0] / w1[1]:.2f} (input {w0[0] / w0[1]:.2f})", fontsize=9)
    print(f"ratio {ratio}: touching {total['kept'] / total['pairs']:.3f} (side-by-side pairs {np.mean(flat):.3f}, stacked pairs {np.mean(tall):.3f}) "
          f"false {total['false']} lone {total['lone']} cut off {total['stray']} holes {total['land_holes']} | angle mean {np.mean(angle):.1f} over 60 {np.mean(np.array(angle) > 60):.3f} "
          f"| displacement mean {np.mean(disp):.2f} p90 {np.percentile(disp, 90):.2f}", flush=True)
fig.tight_layout()
fig.savefig(HERE / ("fig_elongated_area.png" if "--area-unit" in sys.argv else "fig_elongated.png"), dpi=80)
