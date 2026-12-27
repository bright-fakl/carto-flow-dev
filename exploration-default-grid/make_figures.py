"""maps.png and summary.png: the flow cartogram with grid 256 and "auto", input outlines beside each result.

Run from a carto-flow checkout: ``uv run python make_figures.py`` (needs run.py beside it; reads data/results.jsonl).
"""

import json
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.collections import PathCollection
from matplotlib.colors import TwoSlopeNorm
from matplotlib.path import Path as MPath

from run import load, metrics, options

import carto_flow.flow_cartogram as flow

HERE = Path(__file__).parent


def paths(geoms):
    out = []
    for g in geoms:
        rings = [r for p in shapely.get_parts(g) for r in (p.exterior, *p.interiors)]
        out.append(MPath.make_compound_path(*[MPath(np.asarray(r.coords), closed=True) for r in rings]))
    return out


def draw(ax, geoms, color, **kw):
    ax.add_collection(PathCollection(paths(geoms), facecolors=color, **kw))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")


def maps():
    cases = ["counties:pop", "districts:hispanic", "states:pop"]
    configs = ["256/500", "auto/500", "auto/1500"]
    fig, axes = plt.subplots(len(cases), 4, figsize=(18, 11), layout="constrained")
    norm, cmap = TwoSlopeNorm(0, -1, 1), plt.get_cmap("RdBu_r")
    for row, case in zip(axes, cases):
        gdf, col = load(case)
        values = np.asarray(gdf[col], dtype=float)
        draw(row[0], gdf.geometry.values, "#eeeeee", edgecolors="0.3", linewidths=0.2)
        row[0].set_title(f"{case}: input")
        for ax, config in zip(row[1:], configs):
            res = flow.create_flow_cartogram(gdf, col, options=options(config))
            geoms = np.asarray(res.to_geodataframe().geometry.values, dtype=object)
            areas = shapely.area(geoms)
            err = np.log2(areas / (values / values.sum() * areas.sum()))
            m = metrics(geoms, values)
            draw(ax, geoms, cmap(norm(err)), edgecolors="0.25", linewidths=0.15)
            ax.set_title(f"{config}: {m['off20']} off > 20 %, {m['invalid']} invalid")
    fig.colorbar(
        plt.cm.ScalarMappable(norm, cmap), ax=axes, shrink=0.5, label="log2(area / target): red too large, blue too small"
    )
    fig.savefig(HERE / "maps.png", dpi=130)


def summary():
    rows = [json.loads(line) for line in (HERE / "data" / "results.jsonl").read_text().splitlines()]
    by = {(r["case"], r["config"]): r for r in rows}
    cases = [c for c, k in by if k == "256/500" and "off20" in by[c, k] and by[c, k]["n"] > 10]
    fig, axes = plt.subplots(1, 3, figsize=(14, 6), sharey=True, layout="constrained")
    y = np.arange(len(cases))
    specs = [
        ("share of regions off > 10 % (%)", lambda r: 100 * r["off10"] / r["n"], "linear"),
        ("run time (s)", lambda r: r["time"], "log"),
        ("peak memory added by the run (MB)", lambda r: max(r["run_mb"], 1), "log"),
    ]
    for ax, (title, value, scale) in zip(axes, specs):
        for config, marker, color in [("256/500", "o", "#777777"), ("auto/500", "s", "#1f77b4"), ("auto/1500", "x", "#d62728")]:
            ax.plot([value(by[c, config]) for c in cases], y, marker, color=color, label=config, linestyle="none")
        ax.set_xscale(scale)
        ax.set_title(title)
        ax.grid(alpha=0.3)
    axes[0].set_yticks(y, cases)
    axes[0].invert_yaxis()
    axes[0].legend()
    fig.savefig(HERE / "summary.png", dpi=130)


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    maps()
    summary()
