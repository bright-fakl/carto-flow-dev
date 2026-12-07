"""(Written for the tile_size option, now tile_scale: a length factor f is tile_scale = f * f.)

Does tile_size change the assignment, and does a tile-size factor reproduce a compactness setting?

    uv run python tilesize_vs_compactness.py > tilesize_vs_compactness.txt   (also writes fig_tilesize_compactness.png)

Per input: a series over tile_size = factor * default (default compactness) and a series over compactness
(default tile_size). Metrics: mean displacement of the symbols from the centroid of their region, in default
tile steps and in the own tile steps of the run; kept neighbor pairs and false contacts (harness measure);
regions moved: regions whose tiles' mean position lies more than half a default tile step from the run at factor 1
(compactness series: from the default run, same lattice). Reproduction: for each compactness, the factor
whose run has the most regions within half a default step of the compactness run.
"""
import sys
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from scipy.spatial import cKDTree

sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-quality")
import harness as H  # noqa: E402

from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram  # noqa: E402
from carto_flow.symbol_cartogram.layouts.tiles._assignment import tile_step  # noqa: E402

warnings.filterwarnings("ignore")
HERE = __import__("pathlib").Path(__file__).resolve().parent
CASES = ["states", "europe", "cd:Illinois", "co:Maryland", "regions", "seats"]
FACTORS = [0.7, 0.85, 1.0, 1.2, 1.4, 1.7, 2.0]
COMPACT = [0.0, 0.25, 0.5, 0.75, 1.0]


def run(data, **opts):
    kw = {} if data["mode"] == "plain" else {data["mode"]: data["col"]}
    r = create_symbol_cartogram(data["gdf"], layout=TileLayout(**opts), show_progress=False, **kw)
    lr = r.layout_result
    tr = lr.tiling_result
    centers = np.asarray(tr.centers)
    pos = np.array([t.position for t in lr.transforms])
    tile = cKDTree(centers).query(pos)[1]
    src = np.asarray(lr.source_indices)
    got = np.full(len(centers), -1)
    got[tile] = src
    origin = lr.positions[src]
    d = np.hypot(*(pos - origin).T)
    n = len(lr.positions)
    mean_pos = np.array([pos[src == g].mean(0) for g in range(n)])  # position of each region
    return dict(lr=lr, tr=tr, got=got, d=d, step=tile_step(centers), mean_pos=mean_pos, size=lr.metrics.algorithm.tile_size)


def metrics(data, res, step0, ref):
    m = H.measure(data, res["got"], res["tr"])
    moved = np.hypot(*(res["mean_pos"] - ref["mean_pos"]).T) > 0.5 * step0
    return dict(disp0=res["d"].mean() / step0, disp=res["d"].mean() / res["step"], kept=m["kept"], pairs=m["pairs"],
                false=m["false"], moved=int(moved.sum()), n=len(moved))


out = ["input | series | value | tile size | disp (default steps) | disp (own steps) | kept/pairs | false | regions moved vs reference"]
repro = ["input | compactness | best factor | regions within half a default step | of"]
curves = {}
for name in CASES:
    data = H.load(name)
    base = run(data)
    step0, size0 = base["step"], base["size"]
    tile_series, comp_series = {}, {}
    for f in FACTORS:
        res = base if f == 1.0 else run(data, tile_scale=f * f)  # factor f of the tile length = f * f of the tile area
        tile_series[f] = res
        m = metrics(data, res, step0, base)
        out.append(f"{name} | tile_size | x{f} | {res['size']:.0f} | {m['disp0']:.2f} | {m['disp']:.2f} | {m['kept']}/{m['pairs']} | {m['false']} | {m['moved']}/{m['n']}")
        curves.setdefault(name, {}).setdefault("tile", []).append((f, m))
    for c in COMPACT:
        res = run(data, compactness=c)
        comp_series[c] = res
        m = metrics(data, res, step0, base)
        out.append(f"{name} | compactness | {c} | {res['size']:.0f} | {m['disp0']:.2f} | {m['disp']:.2f} | {m['kept']}/{m['pairs']} | {m['false']} | {m['moved']}/{m['n']}")
        curves[name].setdefault("comp", []).append((c, m))
        same_lattice_same_tiles = np.array_equal(res["got"], base["got"])
        best = max(FACTORS, key=lambda f: -np.sum(np.hypot(*(tile_series[f]["mean_pos"] - res["mean_pos"]).T) > 0.5 * step0))
        close = int(np.sum(np.hypot(*(tile_series[best]["mean_pos"] - res["mean_pos"]).T) <= 0.5 * step0))
        repro.append(f"{name} | {c} | x{best} | {close} | {len(res['mean_pos'])}" + (" (compactness run equals the default run)" if same_lattice_same_tiles else ""))
    print(name, "done", flush=True)

(HERE / "tilesize_vs_compactness.txt").write_text("\n".join(out) + "\n\nReproduction of a compactness run by a tile-size factor:\n" + "\n".join(repro) + "\n")
print("\n".join(out)); print("\n".join(repro))

fig, axes = plt.subplots(3, len(CASES), figsize=(3.6 * len(CASES), 9), sharex="col")
for j, name in enumerate(CASES):
    for row, (key, label) in enumerate([("disp0", "displacement, default steps"), ("kept", "neighbor pairs kept"), ("false", "contacts not in the input")]):
        ax = axes[row, j]
        t = curves[name]["tile"]; c = curves[name]["comp"]
        ax.plot([i for i in range(len(t))], [m[key] for _, m in t], "o-", color="C0", label="tile_size factor")
        ax.set_xticks(range(len(t)), [f"x{f}" for f, _ in t], fontsize=7)
        ax2 = ax.twiny()
        ax2.plot(range(len(c)), [m[key] for _, m in c], "s--", color="C3", label="compactness")
        ax2.set_xticks(range(len(c)), [str(v) for v, _ in c], fontsize=7, color="C3")
        lo, hi = ax.get_ylim(), ax2.get_ylim()
        both = (min(lo[0], hi[0]), max(lo[1], hi[1])); ax.set_ylim(both); ax2.set_ylim(both)
        if row == 0:
            ax.set_title(name, fontsize=10, pad=24)
        else:
            ax2.set_xticklabels([])
        if j == 0:
            ax.set_ylabel(label, fontsize=8)
    axes[0, 0].legend(loc="upper left", fontsize=7)
fig.suptitle("blue (bottom axis): tile_size factor of the default; red (top axis): compactness at default tile size", fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "fig_tilesize_compactness.png", dpi=75)
