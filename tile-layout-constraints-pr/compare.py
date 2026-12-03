"""Figures and tables for the hole limit and anchors of the tiles layout.

Reproduce from a carto-flow checkout with the branch::

    uv run python compare.py holes      # matrix of inputs with and without max_hole_tiles=0
    uv run python compare.py anchors    # anchor examples
    uv run python compare.py defaults OUT.json   # positions with default options, to compare two checkouts
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shapely
from matplotlib.patches import Polygon as MplPolygon
from scipy.spatial import cKDTree

from carto_flow.data import load_us_census, load_world
from carto_flow.geo_utils.adjacency import find_bordering_pairs
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram

HERE = Path(__file__).parent
CASES = ["states", "districts", "europe", "africa"]


def load(case):
    """Return (gdf, unit of each row, unit geometries, unit labels, group_by column, unit names)."""
    if case in ("states", "states-all", "districts"):
        st = load_us_census(population=True, contiguous_only=case != "states-all").reset_index(drop=True)
        if case == "states-all":
            st = st.to_crs("ESRI:102003")
        st.index = st["State Name"]
        names = list(st["State Name"])
        labels = list(st["State Abbreviation"])
        if case != "districts":
            return st, np.arange(len(st)), list(st.geometry), labels, None, names
        d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
        d = d.reset_index(drop=True)
        code = {n: i for i, n in enumerate(names)}
        return d, d["State Name"].map(code).to_numpy(), list(st.geometry), labels, "State Name", names
    w = load_world()
    if case == "europe":
        g = w[(w.continent == "Europe") & (w["name"] != "Russia")].to_crs("EPSG:3035")
        window = shapely.box(0.9e6, 0.5e6, 7.5e6, 8.5e6)  # overseas territories lie outside
        g["geometry"] = [
            shapely.union_all([p for p in getattr(x, "geoms", [x]) if p.intersects(window)]) for x in g.geometry
        ]
    else:
        g = w[w.continent == "Africa"].to_crs("ESRI:102022")
    g = g.reset_index(drop=True)
    g.index = g["name"]
    return g, np.arange(len(g)), list(g.geometry), [n[:3].upper() for n in g["name"]], None, list(g["name"])


def run(data, **kw):
    gdf, group = data[0], data[4]
    t0 = time.perf_counter()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        r = create_symbol_cartogram(gdf, group_by=group, layout=TileLayout(**kw), show_progress=False)
    dt = time.perf_counter() - t0
    notes = [str(c.message) for c in caught if "Holes" in str(c.message) or "split" in str(c.message)]
    return r.layout_result, dt, notes


def tile_units(lr, data):
    unit = data[1]
    centers = np.asarray(lr.tiling_result.centers)
    tile = cKDTree(centers).query(np.array([t.position for t in lr.transforms]))[1]
    src = np.arange(len(tile)) if lr.source_indices is None else np.asarray(lr.source_indices)
    out = np.full(len(centers), -1)
    out[tile] = unit[src]
    return out


def neighbors(lr):
    adj = lr.tiling_result.adjacency.tocsr()
    return [adj.indices[adj.indptr[t] : adj.indptr[t + 1]].tolist() for t in range(adj.shape[0])]


def metrics(lr, data, dt):
    geoms = list(shapely.make_valid(np.asarray(data[2], dtype=object)))
    of = tile_units(lr, data)
    centers = np.asarray(lr.tiling_result.centers)
    nbrs = neighbors(lr)
    step = float(np.median(cKDTree(centers).query(centers, k=2)[0][:, 1]))
    disp = [
        np.hypot(*(centers[of == u].mean(0) - np.array(g.centroid.coords[0]))) / step
        for u, g in enumerate(geoms)
        if (of == u).any()
    ]
    touch = set()
    for t in np.flatnonzero(of >= 0):
        for v in nbrs[t]:
            if of[v] >= 0 and of[v] != of[t]:
                touch.add((int(min(of[t], of[v])), int(max(of[t], of[v]))))
    true = {(i, j) for i, j, _ in find_bordering_pairs(geoms)}
    a = lr.metrics.algorithm
    return dict(
        holes=a.n_holes,
        hole_tiles=a.n_hole_tiles,
        disp_mean=float(np.mean(disp)),
        disp_max=float(np.max(disp)),
        touch=len(true & touch) / max(len(true), 1),
        false=len(touch - true),
        split=a.n_split_groups,
        correct=f"{a.regions_correct}/{a.regions_total}",
        seconds=dt,
    )


def draw(ax, lr, data, title, mark):
    from carto_flow.symbol_cartogram.layouts.tiles._constraints import border_tiles, find_holes

    geoms, labels = data[2], data[3]
    of = tile_units(lr, data)
    cents = np.array([g.centroid.coords[0] for g in geoms])
    x, y = ((cents - cents.min(0)) / (cents.max(0) - cents.min(0))).T
    col = np.clip(np.c_[0.35 + 0.55 * x, 0.35 + 0.55 * y, 0.9 - 0.27 * (x + y)], 0, 1)
    polys = lr.tiling_result.polygons
    for g in geoms:
        for p in getattr(g, "geoms", [g]):
            ax.plot(*p.exterior.xy, color="0.75", lw=0.4, zorder=0)
    used = np.flatnonzero(of >= 0)
    for t in used:
        ax.add_patch(MplPolygon(np.asarray(polys[t].exterior.coords), fc=col[of[t]], ec="white", lw=0.3, zorder=1))
    nbrs = neighbors(lr)
    for hole in find_holes(of >= 0, nbrs, border_tiles(nbrs)):
        for t in hole:
            ax.add_patch(MplPolygon(np.asarray(polys[t].exterior.coords), fc="none", ec="red", lw=1.8, zorder=5))
    eps = 1e-3 * np.sqrt(polys[0].area)
    for u in np.unique(of[used]):
        merged = shapely.union_all([polys[t].buffer(eps) for t in np.flatnonzero(of == u)]).buffer(-eps)
        marked = u in mark
        for p in getattr(merged, "geoms", [merged]):
            ax.plot(*p.exterior.xy, color="red" if marked else "k", lw=2.2 if marked else 0.8, zorder=4 if marked else 3)
        c = merged.centroid
        ax.text(c.x, c.y, labels[u], ha="center", va="center", fontsize=5.5, zorder=6)
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")


def pair_figure(name, rows):
    """rows: list of (data, [(title, layout result), ...], marked units)."""
    ncol = max(len(r[1]) for r in rows)
    fig, axes = plt.subplots(len(rows), ncol, figsize=(7 * ncol, 5.6 * len(rows)), squeeze=False)
    for axr, (data, panels, mark) in zip(axes, rows, strict=True):
        boxes = np.array(
            [
                shapely.union_all(
                    [lr.tiling_result.polygons[t] for t in np.flatnonzero(tile_units(lr, data) >= 0)]
                ).bounds
                for _, lr in panels
            ]
        )
        lo, hi = boxes[:, :2].min(0), boxes[:, 2:].max(0)
        pad = 0.04 * (hi - lo).max()
        for ax, (title, lr) in zip(axr, panels, strict=False):
            draw(ax, lr, data, title, mark)
            ax.set_xlim(lo[0] - pad, hi[0] + pad)
            ax.set_ylim(lo[1] - pad, hi[1] + pad)
    plt.tight_layout()
    plt.savefig(HERE / name, dpi=110)
    plt.close()


def describe(m):
    return (
        f"hole tiles {m['hole_tiles']}  disp {m['disp_mean']:.2f}/{m['disp_max']:.1f}  "
        f"touch {m['touch']:.2f}  false {m['false']}  split {m['split']}"
    )


def holes():
    rows, figs = [], []
    for case in CASES:
        data = load(case)
        for tiling in ("hexagon", "square"):
            for comp in ("separate", "connected", "spaced"):
                for c in (0.0, 0.25, 0.5):
                    for pre in (False, True):
                        kw = dict(tiling=tiling, components=comp, compactness=c, pre_morph=pre)
                        base, t0, _ = run(data, **kw)
                        a = metrics(base, data, t0)
                        rows.append(dict(case=case, **kw, variant="off", **a))
                        if a["holes"] == 0:
                            continue
                        new, t1, notes = run(data, max_hole_tiles=0, **kw)
                        b = metrics(new, data, t1)
                        rows.append(dict(case=case, **kw, variant="max_hole_tiles=0", **b, notes="; ".join(notes)))
                        figs.append((a["hole_tiles"], case, kw, data, base, new, a, b))
                        print(case, tiling, comp, c, pre, "|", describe(a), "->", describe(b), notes, flush=True)
        pd.DataFrame(rows).to_csv(HERE / "holes.csv", index=False)
    for case in CASES:
        sel = sorted((f for f in figs if f[1] == case), key=lambda f: -f[0])[:3]
        if not sel:
            print(case, "no holes in any configuration")
            continue
        out = []
        for _, _, kw, data, base, new, a, b in sel:
            tag = f"{kw['tiling']} {kw['components']} c={kw['compactness']} pre_morph={kw['pre_morph']}"
            panels = [(f"{tag}\nbefore: {describe(a)}", base), (f"{tag}\nmax_hole_tiles=0: {describe(b)}", new)]
            out.append((data, panels, ()))
        pair_figure(f"fig_holes_{case}.png", out)


def anchors():
    rows, table = [], []

    def example(case, marked, anchor_fn, title, **kw):
        data = load(case)
        base, t0, _ = run(data, **kw)
        centers = np.asarray(base.tiling_result.centers)
        step = float(np.median(cKDTree(centers).query(centers, k=2)[0][:, 1]))  # distance of neighboring tiles
        anch = anchor_fn(data, step)
        new, t1, notes = run(data, anchors=anch, **kw)
        mark = {data[5].index(n) for n in marked}
        panels = []
        for variant, lr, dt in (("before", base, t0), ("anchored", new, t1)):
            m = metrics(lr, data, dt)
            a = lr.metrics.algorithm
            table.append(
                dict(
                    example=title,
                    variant=variant,
                    lattice=a.n_tiles,
                    usable=a.n_allowed,
                    **m,
                    notes="; ".join(notes) if variant == "anchored" else "",
                )
            )
            panels.append((f"{title}\n{variant}: {describe(m)}", lr))
            print(table[-1], flush=True)
        rows.append((data, panels, mark))

    def inset(data, step):
        x0, y0, _, _ = data[0].drop(["Alaska", "Hawaii", "Puerto Rico"], errors="ignore").total_bounds
        return {"Alaska": (x0 + step, y0 + step), "Hawaii": {"relative_to": "Alaska", "offset": (3, 0)}}

    def shifted(name, dx, dy):
        def fn(data, step):
            c = data[0].geometry[name].centroid
            return {name: (c.x + dx * step, c.y + dy * step)}

        return fn

    def group(data, step):
        member = data[0]["State Name"] == "Florida"
        c = shapely.union_all(list(data[0].geometry[member])).centroid
        return {data[0].index[member][0]: (c.x + 4 * step, c.y)}

    for pre in (False, True):
        example(
            "states-all",
            ["Alaska", "Hawaii"],
            inset,
            f"all states, Alaska and Hawaii as insets, pre_morph={pre}",
            pre_morph=pre,
            compactness=0.5,
        )
    example("africa", ["Madagascar"], shifted("Madagascar", 2, 0), "Africa, Madagascar 2 steps east", compactness=0.5)
    example("europe", ["Iceland"], shifted("Iceland", 3, -1), "Europe, Iceland 3 steps east and 1 south", compactness=0.5)
    example("states", ["Florida"], shifted("Florida", 2, 0), "states, Florida 2 steps east", compactness=0.5)
    for pre in (False, True):
        example(
            "districts",
            ["Florida"],
            group,
            f"districts by state, Florida group 4 steps east, pre_morph={pre}",
            compactness=0.5,
            pre_morph=pre,
        )
    pd.DataFrame(table).to_csv(HERE / "anchors.csv", index=False)
    pair_figure("fig_anchors_states.png", rows[:2])
    pair_figure("fig_anchors_other.png", rows[2:])


def defaults(out):
    res = {}
    for case in CASES:
        data = load(case)
        for c in (0.25, 0.75, 1.0):
            for pre in (False, True):
                lr, _, _ = run(data, compactness=c, pre_morph=pre)
                res[f"{case} c={c} pre_morph={pre}"] = [
                    np.round(np.array([t.position for t in lr.transforms]), 3).tolist(),
                    np.asarray(lr.source_indices).tolist(),
                ]
    with open(out, "w") as f:
        json.dump(res, f)


if __name__ == "__main__":
    warnings.filterwarnings("ignore")
    if sys.argv[1] == "defaults":
        defaults(sys.argv[2])
    else:
        {"holes": holes, "anchors": anchors}[sys.argv[1]]()
