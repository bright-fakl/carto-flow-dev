"""Figures: per dataset input, flow cartogram and surface tension results side by side.

uv run python figures.py [data_dir]
"""

import json
import pickle
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.collections import PatchCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

from common import DATA, DATASETS, HERE, TITLES, load

PALETTE = ["#8dd3c7", "#ffffb3", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5"]


def coloring(geoms):
    g = np.asarray(geoms, dtype=object)
    i, j = shapely.STRtree(g).query(g, predicate="intersects")
    nb = {k: set() for k in range(len(g))}
    for a, b in zip(i, j):
        if a != b:
            nb[a].add(b)
    col = {}
    for k in sorted(nb, key=lambda k: -len(nb[k])):
        used = {col[n] for n in nb[k] if n in col}
        col[k] = next(c for c in range(len(PALETTE)) if c not in used)
    return [PALETTE[col[k]] for k in range(len(g))]


def _path(poly):
    verts, codes = [], []
    for ring in [poly.exterior, *poly.interiors]:
        c = np.asarray(ring.coords)
        verts.append(c)
        codes.append([MPath.MOVETO] + [MPath.LINETO] * (len(c) - 2) + [MPath.CLOSEPOLY])
    return MPath(np.concatenate(verts), np.concatenate(codes))


def draw(ax, geoms, colors, labels, title, extent=None, fontsize=5):
    patches, fc = [], []
    for g, c in zip(geoms, colors):
        for p in getattr(g, "geoms", [g]):
            if isinstance(p, shapely.Polygon) and not p.is_empty:
                patches.append(PathPatch(_path(p)))
                fc.append(c)
    ax.add_collection(PatchCollection(patches, facecolor=fc, edgecolor="#333333", linewidth=0.35))
    for g, lab in zip(geoms, labels):
        big = max(getattr(g, "geoms", [g]), key=lambda p: p.area)
        x, y = big.representative_point().coords[0]
        ax.text(x, y, lab, ha="center", va="center", fontsize=fontsize, color="#222222")
    b = shapely.total_bounds(geoms) if extent is None else extent
    ax.set_xlim(b[0], b[2])
    ax.set_ylim(b[1], b[3])
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(title, fontsize=8)


def fmt(m, area=True):
    s = f"IPQ mean {m['ipq_mean']:.2f}, min {m['ipq_min']:.2f}"
    return s + (f"; area err max {100 * m['area_err_max']:.1f}%" if area else "")


def records(data_dir):
    out = {}
    for f in sorted(data_dir.glob("metrics_*.jsonl")):
        for line in open(f):
            r = json.loads(line)
            out[(r["dataset"], r["run"], r.get("outline"), r.get("s"))] = r
    return out


def results(data_dir, name):
    res = None
    for o in ["fixed", "pull", "free"]:
        f = data_dir / f"st_{name}_{o}.pkl"
        if f.exists():
            r = pickle.loads(f.read_bytes())
            if res is None:
                res = r
            else:
                res["runs"].update(r["runs"])
    return res


def common_extent(geom_lists, pad=0.02):
    b = np.array([shapely.total_bounds(g) for g in geom_lists])
    e = np.array([b[:, 0].min(), b[:, 1].min(), b[:, 2].max(), b[:, 3].max()])
    w = max(e[2] - e[0], e[3] - e[1]) * pad
    return e + np.array([-w, -w, w, w])


def strength_figure(name, res, recs, outline, strengths, out):
    gdf, col, lab = load(name)
    labels = list(gdf[lab])
    colors = coloring(res["input"])
    panels = [("input", res["input"], recs[(name, "input", None, None)])]
    panels.append(("flow cartogram", res["flow"], recs[(name, "flow", None, None)]))
    for s in strengths:
        panels.append((f"surface tension s={s:g}", res["runs"][(outline, s)]["geoms"], recs[(name, "st", outline, s)]))
    ext = common_extent([p[1] for p in panels[1:]])
    n = len(panels)
    ncol = 4
    nrow = int(np.ceil(n / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.2 * ncol, 3.9 * nrow))
    for ax in axes.ravel():
        ax.set_axis_off()
    for ax, (t, g, m) in zip(axes.ravel(), panels):
        draw(ax, g, colors, labels, f"{t}\n{fmt(m, t != 'input')}", extent=None if t == "input" else ext)
    fig.suptitle(f"{TITLES[name]}: outline '{outline}'", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)


def outline_figure(name, res, recs, s, out):
    gdf, col, lab = load(name)
    labels = list(gdf[lab])
    colors = coloring(res["input"])
    panels = [("flow cartogram", res["flow"], recs[(name, "flow", None, None)])]
    for o in ["fixed", "pull", "free"]:
        panels.append((f"s={s:g}, outline '{o}'", res["runs"][(o, s)]["geoms"], recs[(name, "st", o, s)]))
    vf = DATA / f"voronoi_{name}.pkl"
    if vf.exists() and (name, "voronoi", None, None) in recs:
        panels.append(("reference: Voronoi cartogram\n(power diagram, flow outline)", pickle.loads(vf.read_bytes()),
                       recs[(name, "voronoi", None, None)]))
    ext = common_extent([p[1] for p in panels])
    fig, axes = plt.subplots(1, len(panels), figsize=(4.2 * len(panels), 4.4))
    for ax, (t, g, m) in zip(axes, panels):
        draw(ax, g, colors, labels, f"{t}\n{fmt(m)}", extent=ext)
    fig.suptitle(f"{TITLES[name]}: outline modes", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)


def extra_figure(name, res, recs, data_dir, out):
    """Low strengths (outline weight 1) and a stronger outline pull (weight 30)."""
    ex = {}
    for line in open(data_dir / f"extra_{name}.jsonl"):
        r = json.loads(line)
        ex[(r["mu"], r["s"])] = r
    g1 = pickle.loads((data_dir / f"extra_{name}_1.pkl").read_bytes())
    g30 = pickle.loads((data_dir / f"extra_{name}_30.pkl").read_bytes())
    gdf, col, lab = load(name)
    labels = list(gdf[lab])
    colors = coloring(res["input"])
    panels = [("flow cartogram", res["flow"], recs[(name, "flow", None, None)])]
    for s in sorted(g1):
        panels.append((f"pull weight 1, s={s:g}", g1[s], ex[(1.0, s)]))
    panels.append(("pull weight 1, s=0.1", res["runs"][("pull", 0.1)]["geoms"], recs[(name, "st", "pull", 0.1)]))
    for s in sorted(g30):
        panels.append((f"pull weight 30, s={s:g}", g30[s], ex[(30.0, s)]))
    ext = common_extent([p[1] for p in panels])
    ncol = 4
    nrow = int(np.ceil(len(panels) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.2 * ncol, 3.9 * nrow))
    for ax in axes.ravel():
        ax.set_axis_off()
    for ax, (t, g, m) in zip(axes.ravel(), panels):
        draw(ax, g, colors, labels, f"{t}\n{fmt(m)}", extent=ext)
    fig.suptitle(f"{TITLES[name]}: low strengths and a stronger outline pull", fontsize=11)
    fig.tight_layout()
    fig.savefig(out, dpi=130)
    plt.close(fig)


if __name__ == "__main__":
    data_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA
    recs = records(data_dir)
    for name in DATASETS:
        res = results(data_dir, name)
        if res is None:
            continue
        keys = res["runs"].keys()
        outlines = sorted({k[0] for k in keys})
        strengths = sorted({k[1] for k in keys})
        for o in outlines:
            strength_figure(name, res, recs, o, [s for s in strengths if s > 0], HERE / f"{name}_strength_{o}.png")
        if len(outlines) == 3:
            outline_figure(name, res, recs, 1.0, HERE / f"{name}_outline.png")
        if (data_dir / f"extra_{name}_30.pkl").exists() and (data_dir / f"extra_{name}_1.pkl").exists():
            extra_figure(name, res, recs, data_dir, HERE / f"{name}_extra.png")
