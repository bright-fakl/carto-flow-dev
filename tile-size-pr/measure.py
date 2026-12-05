"""Layouts of the tiles layout at tile sizes around the default, and the hole counts (run from the branch)."""
import sys, time, warnings
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tile-quality"))
import harness as H
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram

warnings.filterwarnings("ignore")
FACTORS = (0.8, 0.9, 1.0, 1.1, 1.25)

def run(data, size):
    g = data["gdf"]
    kw = {} if data["mode"] == "plain" else {data["mode"]: data["col"]}
    t = time.perf_counter()
    lr = create_symbol_cartogram(g, layout=TileLayout(tile_size=size), show_progress=False, **kw).layout_result
    t = time.perf_counter() - t
    c = np.asarray(lr.tiling_result.centers)
    pos = np.array([x.position for x in lr.transforms])
    tile = np.argmin(((pos[:, None] - c[None]) ** 2).sum(-1), axis=1)
    got = np.full(len(c), -1)
    got[tile] = lr.source_indices
    return got, lr, t

H.run(H.load("pa"))
out = []
for name in ["states", "europe", "africa", "co:Washington", "co:South Carolina", "regions", "seats"]:
    data = H.load(name)
    geoms = list(data["gdf"].geometry)
    base = run(data, None)[1].metrics.algorithm.tile_size
    cen = np.array([g.centroid.coords[0] for g in geoms])
    u = (cen - cen.min(0)) / np.ptp(cen, axis=0)
    col = np.c_[0.35 + 0.55 * u[:, 0], 0.4 + 0.45 * u[:, 1], 0.85 - 0.45 * u[:, 0]]
    fig, axes = plt.subplots(1, len(FACTORS), figsize=(5.2 * len(FACTORS), 5.2), sharex=True, sharey=True)
    for ax, f in zip(axes, FACTORS):
        try:
            got, lr, dt = run(data, None if f == 1.0 else base * f)
        except ValueError as e:
            out.append(f"{name:18s} x{f}: {e}")
            continue
        m = H.measure(data, got, lr.tiling_result)
        a = lr.metrics.algorithm
        line = (f"{name:18s} x{f:<4}: touching {m['kept']}/{m['pairs']} false {m['false']} alone {m['lone']} "
                f"split {m['split']}/{m['units']} wrong count {m['wrong_count']} holes {a.n_holes} (over land {a.n_land_holes}; harness {m['holes']}/{m['land_holes']}) "
                f"pockets {a.n_pockets} {dt:.1f}s")
        out.append(line)
        print(line, flush=True)
        for t in np.flatnonzero(got >= 0):
            ax.add_patch(MP(np.asarray(lr.tiling_result.polygons[t].exterior.coords), fc=col[got[t]], ec="white", lw=0.4))
        for g in geoms:
            for p in shapely.get_parts(g):
                ax.plot(*np.asarray(p.exterior.coords).T, color="0.45", lw=0.3)
        ax.set_title(f"tile size x{f}" + (" (default)" if f == 1.0 else "") + f"\ntouching {m['kept']}/{m['pairs']}, split {m['split']}, holes {a.n_holes}", fontsize=10)
    b = shapely.total_bounds(geoms)
    pad = 0.25 * max(b[2] - b[0], b[3] - b[1])
    for ax in axes:
        ax.set_xlim(b[0] - pad, b[2] + pad); ax.set_ylim(b[1] - pad, b[3] + pad); ax.set_aspect("equal"); ax.axis("off")
    fig.suptitle(f"{name} (outline: input)"); fig.tight_layout()
    fig.savefig(HERE / f"fig_size_{name.replace(':', '_').replace(' ', '')}.png", dpi=85); plt.close(fig)
(HERE / "measures.txt").write_text("\n".join(out) + "\n")
