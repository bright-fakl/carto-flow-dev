"""(tile_size factors v are run as tile_scale = v * v.)

Shape of the layout at tile_size factors and compactness values (same inputs and seed as tilesize_vs_compactness.py).

    uv run python shapes_vs_tilesize.py     (writes shapes_vs_tilesize.txt and fig_shape.png)

Whole layout: Polsby-Popper 4*pi*area/length^2 of the union of the used tiles (length includes the boundaries of
holes), convex hull solidity (area / hull area), holes (interior rings), detached pieces (polygons of the union).
group_by and tile_count: the same per group with at least 3 tiles (mean and worst), and the detached pieces per
group summed. Reference: the same measures of the union of the input geometries.
"""
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from scipy.spatial import cKDTree

sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-quality")
import harness as H  # noqa: E402

from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram  # noqa: E402

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
CASES = ["states", "europe", "cd:Illinois", "co:Maryland", "regions", "seats"]
FACTORS = [0.7, 0.85, 1.0, 1.2, 1.4, 1.7, 2.0]
COMPACT = [0.0, 0.25, 0.5, 0.75, 1.0]


def shape(geom):
    """Polsby-Popper, solidity, holes, pieces of a (multi)polygon."""
    polys = list(shapely.get_parts(geom))
    area, length = geom.area, geom.length
    holes = sum(len(p.interiors) for p in polys)
    return dict(pp=4 * np.pi * area / length**2, sol=area / geom.convex_hull.area, holes=holes, pieces=len(polys))


def union_of(polys, size):
    grid = size * 1e-4
    return shapely.union_all([shapely.set_precision(p, grid_size=grid) for p in polys])


def run(data, **opts):
    kw = {} if data["mode"] == "plain" else {data["mode"]: data["col"]}
    r = create_symbol_cartogram(data["gdf"], layout=TileLayout(**opts), show_progress=False, **kw)
    lr = r.layout_result
    tr = lr.tiling_result
    centers = np.asarray(tr.centers)
    pos = np.array([t.position for t in lr.transforms])
    tile = cKDTree(centers).query(pos)[1]
    src = np.asarray(lr.source_indices)
    size = lr.metrics.algorithm.tile_size
    polys = [tr.polygons[t] for t in tile]
    whole = shape(union_of(polys, size))
    if data["mode"] == "plain":
        grp = None
    else:
        unit = np.asarray(data["unit"])[src] if data["mode"] == "group_by" else src
        parts = []
        for u in np.unique(unit):
            sel = [p for p, k in zip(polys, unit) if k == u]
            if len(sel) >= 3:
                parts.append(shape(union_of(sel, size)))
        grp = dict(pp_mean=np.mean([p["pp"] for p in parts]), pp_worst=min(p["pp"] for p in parts),
                   sol_mean=np.mean([p["sol"] for p in parts]), sol_worst=min(p["sol"] for p in parts),
                   pieces=sum(p["pieces"] for p in parts), holes=sum(p["holes"] for p in parts), n=len(parts))
    return size, whole, grp


lines = ["input | series | value | PP | solidity | holes | pieces | group PP mean / worst | group solidity mean / worst | group pieces, holes (groups with >= 3 tiles)"]
res = {}
for name in CASES:
    data = H.load(name)
    ref = shape(shapely.union_all(list(data["gdf"].geometry)))
    lines.append(f"{name} | input geometries | - | {ref['pp']:.3f} | {ref['sol']:.3f} | {ref['holes']} | {ref['pieces']} | | |")
    base = run(data)
    for series, values, key in [("tile_size", FACTORS, "size_factor"), ("compactness", COMPACT, "compactness")]:
        for v in values:
            if series == "tile_size":
                size, whole, grp = base if v == 1.0 else run(data, tile_scale=v * v)  # length factor v = area factor v * v
                label = f"x{v}"
            else:
                size, whole, grp = run(data, compactness=v)
                label = str(v)
            res.setdefault(name, {}).setdefault(series, []).append((v, whole, grp))
            g = "" if grp is None else (f"{grp['pp_mean']:.3f} / {grp['pp_worst']:.3f} | {grp['sol_mean']:.3f} / {grp['sol_worst']:.3f} | {grp['pieces']}, {grp['holes']} ({grp['n']} groups)")
            if grp is None:
                g = " | | "
            lines.append(f"{name} | {series} | {label} | {whole['pp']:.3f} | {whole['sol']:.3f} | {whole['holes']} | {whole['pieces']} | {g}")
    res[name]["ref"] = ref
    print(name, "done", flush=True)

# reproduction by shape: for each compactness, the factor with the closest (PP, solidity) of the whole layout
rep = ["", "Closest tile-size factor by shape (whole layout, distance in PP and solidity) to each compactness run:", "input | compactness | PP, solidity | closest factor | PP, solidity | difference (max of the two)"]
for name in CASES:
    for c, w, _ in res[name]["compactness"]:
        f, wf, _ = min(res[name]["tile_size"], key=lambda t: max(abs(t[1]["pp"] - w["pp"]), abs(t[1]["sol"] - w["sol"])))
        diff = max(abs(wf["pp"] - w["pp"]), abs(wf["sol"] - w["sol"]))
        rep.append(f"{name} | {c} | {w['pp']:.3f}, {w['sol']:.3f} | x{f} | {wf['pp']:.3f}, {wf['sol']:.3f} | {diff:.3f}")
(HERE / "shapes_vs_tilesize.txt").write_text("\n".join(lines + rep) + "\n")
print("\n".join(lines + rep))

fig, axes = plt.subplots(4, len(CASES), figsize=(3.6 * len(CASES), 12))
rows = [("pp", "Polsby-Popper, whole layout"), ("sol", "solidity, whole layout"), ("pieces", "detached pieces + holes, whole layout"),
        ("gpp", "mean Polsby-Popper per group")]
for j, name in enumerate(CASES):
    for i, (key, label) in enumerate(rows):
        ax = axes[i, j]
        t, c = res[name]["tile_size"], res[name]["compactness"]

        def val(entry):
            _, w, g = entry
            if key == "pieces":
                return w["pieces"] + w["holes"]
            if key == "gpp":
                return np.nan if g is None else g["pp_mean"]
            return w[key]

        ax.plot(range(len(t)), [val(e) for e in t], "o-", color="C0")
        ax.set_xticks(range(len(t)), [f"x{e[0]}" for e in t], fontsize=7)
        ax2 = ax.twiny()
        ax2.plot(range(len(c)), [val(e) for e in c], "s--", color="C3")
        ax2.set_xticks(range(len(c)), [str(e[0]) for e in c], fontsize=7, color="C3")
        if key in ("pp", "sol"):
            ax.axhline(res[name]["ref"][key], color="0.6", lw=0.8, ls=":")
        lo, hi = ax.get_ylim(), ax2.get_ylim()
        both = (min(lo[0], hi[0]), max(lo[1], hi[1]))
        ax.set_ylim(both); ax2.set_ylim(both)
        if i == 0:
            ax.set_title(name, fontsize=10, pad=24)
        else:
            ax2.set_xticklabels([])
        if j == 0:
            ax.set_ylabel(label, fontsize=8)
        if key == "gpp" and np.isnan(val(t[0])):
            ax.text(0.5, 0.5, "one tile per region:\nno groups", ha="center", transform=ax.transAxes, fontsize=8)
fig.suptitle("blue (bottom axis): tile_size factor; red (top axis): compactness; dotted: input geometries", fontsize=10)
fig.tight_layout()
fig.savefig(HERE / "fig_shape.png", dpi=70)
