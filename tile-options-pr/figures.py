"""Figures of the tile options PR (run from the branch: uv run python figures.py <name> ...).

names: size, compactness, components, displacement <tag>
The "before" panels of size and compactness are the default options: before this PR the options
did nothing, and the layout with default options is the same as before (see same_tiles.py).
"""
import sys
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
sys.path.insert(0, "/home/fakl/carto-flow-dev/tile-quality")
import harness as H  # noqa: E402

from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram  # noqa: E402

warnings.filterwarnings("ignore")


def colors(geoms):
    cen = np.array([g.centroid.coords[0] for g in geoms])
    u = (cen - cen.min(0)) / np.ptp(cen, axis=0)
    return np.c_[0.35 + 0.55 * u[:, 0], 0.4 + 0.45 * u[:, 1], 0.85 - 0.45 * u[:, 0]]


def run(data, layout, **kw):
    kw = {**({} if data["mode"] == "plain" else {data["mode"]: data["col"]}), **kw}
    return create_symbol_cartogram(data["gdf"], layout=layout, show_progress=False, **kw)


def draw(ax, data, result, title):
    geoms = list(data["gdf"].geometry)
    col = colors(geoms)
    lr = result.layout_result
    for p in lr.tiles_gdf.geometry:
        ax.add_patch(plt.Polygon(np.asarray(p.exterior.coords), fc="none", ec="0.8", lw=0.4))
    sym = result.symbols
    for g, o in zip(sym.geometry, sym["original_index"]):
        ax.add_patch(plt.Polygon(np.asarray(g.exterior.coords), fc=col[o], ec="white", lw=0.3))
    for g in geoms:
        for p in shapely.get_parts(g):
            ax.plot(*np.asarray(p.exterior.coords).T, color="0.5", lw=0.3)
    ax.set_title(title, fontsize=9)
    ax.set_aspect("equal")
    ax.axis("off")


def frame(axes, data, results=(), pad=0.05):
    """Common limits: the input and every tile drawn."""
    boxes = [shapely.total_bounds(list(data["gdf"].geometry))]
    boxes += [r.layout_result.tiles_gdf.total_bounds for r in results]
    b = np.array([min(x[0] for x in boxes), min(x[1] for x in boxes), max(x[2] for x in boxes), max(x[3] for x in boxes)])
    p = pad * max(b[2] - b[0], b[3] - b[1])
    for ax in axes:
        ax.set_xlim(b[0] - p, b[2] + p)
        ax.set_ylim(b[1] - p, b[3] + p)


def size_figure():
    rows = [
        ("states, one tile per region, size = Population", "states", {"size": "Population"}, "normalization"),
        ("states grouped by region, size = Population", "regions", {"size": "Population"}, "normalization"),
        ("US House seats (tile_count), no size column", "seats", {}, "expansion"),
        ("US House seats (tile_count), size = Population", "seats", {"size": "Population"}, "expansion"),
    ]
    fig, axes = plt.subplots(len(rows), 2, figsize=(11, 4.6 * len(rows)))
    for (name, case, kw, kind), pair in zip(rows, axes):
        data = H.load(case)
        if kind == "normalization":
            variants = [("before (any normalization): max", dict(size_normalization="max")),
                        ("after: size_normalization=total", dict(size_normalization="total"))]
        else:
            variants = [("before: tile_size_expansion=copied", dict(tile_size_expansion="copied")),
                        ("after: tile_size_expansion=shared", dict(tile_size_expansion="shared"))]
        results = []
        for ax, (label, extra) in zip(pair, variants):
            r = run(data, TileLayout(), **kw, **extra)
            results.append(r)
            draw(ax, data, r, f"{name}\n{label}, tile size {r.layout_result.metrics.algorithm.tile_size:.0f}")
        frame(pair, data, results)
    fig.tight_layout()
    fig.savefig(HERE / "fig_size.png", dpi=80)


def compactness_figure():
    cases = ["states", "europe", "n-america"]
    values = [None, 0.5, 0.75, 1.0]
    fig, axes = plt.subplots(len(cases), len(values), figsize=(4.4 * len(values), 4.2 * len(cases)))
    for case, row in zip(cases, axes):
        data = H.load(case)
        results = []
        for ax, c in zip(row, values):
            r = run(data, TileLayout(compactness=c))
            results.append(r)
            got, tr, _, _ = H.run(data, TileLayout(compactness=c))
            m = H.measure(data, got, tr)
            label = "default (before: the option was ignored)" if c is None else f"compactness={c}"
            draw(ax, data, r, f"{case}: {label}\ntouching {m['kept']}/{m['pairs']}, false contacts {m['false']}")
        frame(row, data, results)
    fig.tight_layout()
    fig.savefig(HERE / "fig_compactness.png", dpi=75)


def components_figure():
    cases = ["asia", "n-america", "europe"]
    values = [("default", {}), ("separate", dict(compactness=0.5)), ("connected", dict(compactness=0.5, components="connected")),
              ("spaced", dict(compactness=0.5, components="spaced"))]
    fig, axes = plt.subplots(len(cases), len(values), figsize=(4.4 * len(values), 4.2 * len(cases)))
    for case, row in zip(cases, axes):
        data = H.load(case)
        results = []
        for ax, (label, kw) in zip(row, values):
            r = run(data, TileLayout(**kw))
            results.append(r)
            got, tr, _, _ = H.run(data, TileLayout(**kw))
            m = H.measure(data, got, tr)
            extra = "" if label == "default" else ", compactness=0.5"
            draw(ax, data, r, f"{case}: components={label}{extra}\ntouching {m['kept']}/{m['pairs']}, false contacts {m['false']}")
        frame(row, data, results)
    fig.tight_layout()
    fig.savefig(HERE / "fig_components.png", dpi=75)


def displacement_figure(tag):
    """Displacement arrows of the states (one tile per region) and of the seats (tile_count)."""
    from carto_flow.symbol_cartogram.visualization import plot_displacement

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for ax, case, kw in [(axes[0], "states", {"size": "Population"}), (axes[1], "seats", {})]:
        data = H.load(case)
        r = run(data, TileLayout(), **kw)
        try:
            plot_displacement(r, ax=ax)
            ax.set_title(f"{case}: plot_displacement ({tag})", fontsize=9)
        except Exception as e:
            ax.text(0.5, 0.5, f"{type(e).__name__}:\n{str(e)[:70]}", ha="center", transform=ax.transAxes, fontsize=9)
            ax.set_title(f"{case}: plot_displacement ({tag})", fontsize=9)
        ax.set_aspect("equal")
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(HERE / f"fig_displacement_{tag}.png", dpi=80)


if __name__ == "__main__":
    for name in sys.argv[1:]:
        if name == "size":
            size_figure()
        elif name == "compactness":
            compactness_figure()
        elif name == "components":
            components_figure()
        elif name.startswith("displacement"):
            displacement_figure(name.split(":")[1])
