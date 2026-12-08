"""Figures of study 4: map grids (regions below 0.95 x floor hatched) and Brazil's coast share vs q.

usage: python figs.py
"""

import os
import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

import analyze as A  # noqa: E402

H = A.H
FIG = H + "/figs"
os.makedirs(FIG, exist_ok=True)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
QS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]


def draw(ax, g, below, ref=None):
    cmap = plt.get_cmap("tab20")
    for i, geom in enumerate(g):
        for p in shapely.get_parts(geom):
            x, y = p.exterior.xy
            ax.fill(x, y, color=cmap(i % 20), alpha=0.55 if i != ref else 0.9, lw=0)
            ax.plot(x, y, color="#333333", lw=0.4)
            if i in below:
                ax.fill(x, y, facecolor="none", edgecolor="#191919", hatch="////", lw=0)
    # frame the main parts (the largest part of each region), so that small distant islands do not shrink the map
    main = [max(shapely.get_parts(geom), key=lambda p: p.area) for geom in g]
    x0, y0, x1, y1 = shapely.total_bounds(np.asarray(main, dtype=object))
    pad = 0.03 * max(x1 - x0, y1 - y0)
    ax.set_xlim(x0 - pad, x1 + pad)
    ax.set_ylim(y0 - pad, y1 + pad)
    ax.set_aspect("equal")
    ax.axis("off")


def grid(case, rows, cols, name, ref=None, title=""):
    """rows: list of (label, (s, cw)); cols: list of (label, (mode, w, q))."""
    info = A.start(case)
    runs = A.load(case)
    fig, axes = plt.subplots(len(rows), len(cols), figsize=(2.3 * len(cols), 2.6 * len(rows)), squeeze=False)
    for r, (rl, (s, cw)) in enumerate(rows):
        for c, (cl, (mode, w, q)) in enumerate(cols):
            ax = axes[r, c]
            k = (case, s, cw, "none", 0.0, 0.0) if q == 0 else (case, s, cw, mode, w, q)
            if k not in runs or "error" in runs[k]:
                ax.axis("off")
                continue
            m = A.metrics(case, runs[k], info)
            draw(ax, m["g"], m["below"], ref)
            sub = f"{cl}" + (f"\nBrazil {m['f'][ref]:.2f}" if case == "sa" else "") + f"  below {len(m['below'])}"
            ax.set_title(sub, fontsize=7)
            if c == 0:
                ax.text(-0.05, 0.5, rl, transform=ax.transAxes, rotation=90, va="center", ha="right", fontsize=8)
    fig.suptitle(title, fontsize=9)
    fig.tight_layout()
    fig.savefig(f"{FIG}/{name}.png", dpi=110)
    plt.close(fig)


def sa_maps():
    rows = [(f"coast_weight {cw:g}", (1.0, cw)) for cw in (0.0, 3.0, 30.0)]
    for mode, w in [("barrier", 0.0), ("quad", 8.0), ("quad", 32.0), ("lin", 1.0), ("lin", 0.5), ("combo", 8.0),
                    ("discount", 0.0)]:
        cols = [(f"q {q:g}", (mode, w, q)) for q in QS]
        lab = mode if mode in ("barrier", "discount") else f"{mode} w={w:g}"
        grid("sa", rows, cols, f"sa_{mode}_{w:g}", 4,
             f"SA, strength 1, {lab} (columns q; hatched: coast < 0.95 x floor; Brazil opaque)")
    # weight continuity at q 0.6
    for mode, ws in [("quad", (1, 2, 4, 8, 16, 32, 64)), ("lin", (0.25, 0.5, 0.75, 1, 1.5, 2, 3))]:
        cols = [(f"w {w:g}", (mode, float(w), 0.6)) for w in ws]
        grid("sa", [("coast_weight 0", (1.0, 0.0))], cols, f"sa_weights_{mode}_q0.6", 4,
             f"SA, strength 1, coast_weight 0, q 0.6, {mode} penalty: weight sweep")


def other_maps():
    for case in ("us", "eu"):
        rows = [("strength 1, cw 0", (1.0, 0.0)), ("default (0.3, 30)", (0.3, 30.0))]
        for mode, w in [("barrier", 0.0), ("quad", 32.0), ("lin", 1.0)]:
            cols = [(f"q {q:g}", (mode, w, q)) for q in QS]
            lab = mode if mode == "barrier" else f"{mode} w={w:g}"
            grid(case, rows, cols, f"{case}_{mode}_{w:g}", None, f"{case.upper()}, {lab} (hatched: coast < 0.95 x floor)")


def share_plot():
    info = A.start("sa")
    runs = A.load("sa")
    variants = [("barrier", 0.0), ("discount", 0.0), ("quad", 8.0), ("quad", 32.0), ("lin", 0.5), ("lin", 1.0),
                ("combo", 8.0)]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
    for ax, cw in zip(axes, (0.0, 3.0, 30.0)):
        base = A.metrics("sa", runs[("sa", 1.0, cw, "none", 0.0, 0.0)], info)["f"][4]
        for (mode, w), col in zip(variants, SERIES):
            ys = [base] + [A.metrics("sa", runs[("sa", 1.0, cw, mode, w, q)], info)["f"][4] for q in QS[1:]]
            lab = mode if mode in ("barrier", "discount") else f"{mode} w={w:g}"
            ax.plot(QS, ys, color=col, lw=2, marker="o", ms=5, label=lab)
        ax.axhline(info[2][4], color="#666666", lw=1, ls="--")
        ax.text(0.02, info[2][4] + 0.01, "input share", fontsize=7, color="#666666")
        ax.set_title(f"coast_weight {cw:g}", fontsize=9)
        ax.set_xlabel("q (discount: e)")
        ax.grid(color="#e5e5e5", lw=0.6)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
    axes[0].set_ylabel("Brazil coast share of perimeter")
    axes[-1].legend(fontsize=7, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.suptitle("Equal-area South America, strength 1: Brazil's coast share vs q", fontsize=10)
    fig.tight_layout()
    fig.savefig(f"{FIG}/sa_brazil_share_vs_q.png", dpi=120)
    plt.close(fig)


if __name__ == "__main__":
    share_plot()
    sa_maps()
    if A.load("us"):
        other_maps()
