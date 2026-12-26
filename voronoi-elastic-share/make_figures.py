"""Draw the figures of the page from the pickled results in a directory ``res`` next to the benchmark script.

Each file is ``<version>_<data>_<weighted>_<strength>[_<n_iter>].pkl`` with the input union (``inp``), the final
boundary (``B``) and the cells (``cells``); ``main`` is the base and ``B`` the branch.

usage: python make_figures.py RESULTS_DIRECTORY
"""

import pickle
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely

RES = Path(sys.argv[1])
OUT = Path(__file__).parent
DATA = {"us": "US states", "europe": "Europe", "africa": "Africa"}
RUN = {0: "unweighted", 1: "population"}


def load(version, data, weighted, strength, n_iter=None):
    name = f"{version}_{data}_{weighted}_{strength}" + (f"_{n_iter}" if n_iter else "")
    return pickle.load(open(RES / f"{name}.pkl", "rb"))


def lines(ax, geom, **kw):
    for part in shapely.get_parts(shapely.boundary(geom)):
        x, y = shapely.get_coordinates(part).T
        ax.plot(x, y, **kw)


def panel(ax, result, inp, window, title):
    if result is not None:
        for cell in result["cells"]:
            lines(ax, cell, color="0.65", lw=0.4)
        lines(ax, result["B"], color="black", lw=0.9)
    lines(ax, inp, color="#d62728", lw=0.7)
    ax.set_xlim(window[0], window[2])
    ax.set_ylim(window[1], window[3])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title(title, fontsize=9)


def window_of(geoms, frac=None):
    x0, y0, x1, y1 = shapely.total_bounds(geoms)
    pad = 0.02 * max(x1 - x0, y1 - y0)
    x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
    if frac is None:
        return x0, y0, x1, y1
    w, h = x1 - x0, y1 - y0
    return x0 + frac[0] * w, y0 + frac[1] * h, x0 + frac[2] * w, y0 + frac[3] * h


def grid(name, rows, columns, zoom=None, width=4.6):
    """One row per (data, weighted), one column per (title, version, strength, n_iter)."""
    fig, axes = plt.subplots(len(rows), len(columns) + 1, figsize=(width * (len(columns) + 1), 0.75 * width * len(rows)))
    for row, (data, weighted) in zip(axes, rows, strict=True):
        results = [load(v, data, weighted, s, n) for _, v, s, n in columns]
        inp = results[0]["inp"]
        window = window_of([inp] + [r["B"] for r in results], zoom[data] if zoom else None)
        panel(row[0], None, inp, window, f"{DATA[data]}, {RUN[weighted]}: input outline")
        for ax, result, column in zip(row[1:], results, columns, strict=True):
            panel(ax, result, inp, window, column[0])
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=110)
    plt.close(fig)


rows = [(d, w) for d in DATA for w in (0, 1)]
defaults = [("main, default (strength 0.3)", "main", 0.3, None), ("new, default (strength 1.0)", "B", 1.0, None)]
grid("defaults.png", rows, defaults)
zoom = {"us": (0.62, 0.15, 1.0, 0.85), "europe": (0.0, 0.0, 0.55, 0.55), "africa": (0.0, 0.4, 0.55, 1.0)}
grid("zoom.png", rows, defaults, zoom=zoom)
grid(
    "default_choice.png",
    rows,
    [
        ("main, strength 0.3", "main", 0.3, None),
        ("new, strength 0.3", "B", 0.3, None),
        ("new, strength 1.0", "B", 1.0, None),
    ],
)
grid("strength.png", [("us", 0), ("us", 1)], [(f"new, strength {s}", "B", s, None) for s in (0.1, 0.3, 0.5, 1.0)], width=3.8)
grid(
    "few_iterations.png",
    [("us", 0), ("us", 1)],
    [(f"new, strength 1.0, n_iter {n or 30}", "B", 1.0, n) for n in (5, 10, 20, None)],
    width=3.8,
)
