"""Figures of study 5 (release x q).

usage: python figs5.py   writes figs/*.png
"""

import os
import pickle

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import shapely  # noqa: E402

import analyze as A  # noqa: E402
from analyze5 import BR, QS_SA, RELS_SA, SETTINGS, VARIANTS  # noqa: E402

H = os.path.dirname(os.path.abspath(__file__))
FIG = H + "/figs"
os.makedirs(FIG, exist_ok=True)
M = pickle.load(open(f"{H}/data/metrics5.pkl", "rb"))["metrics"]
NAMES = ['Arg', 'Chi', 'Fal', 'Uru', 'Bra', 'Bol', 'Per', 'Col', 'Ven', 'Guy', 'Sur', 'Ecu', 'Par']
SERIES = ["#257de0", "#f47230", "#00b894"]
INK, MUTED = "#222222", "#666666"


def get(s, cw, mode, w, q, rel):
    return M[("sa", s, cw, "none", 0.0, 0.0, rel)] if q == 0 else M[("sa", s, cw, mode, w, q, rel)]


def brl(m):
    return sorted(NAMES[b if a == BR else a] for a, b in m["lost"] if BR in (a, b))


def heatmaps(kind):
    """kind 'total' (all lost pairs) or 'brazil' (Brazil's lost pairs, names in the cells)."""
    fig, axes = plt.subplots(3, 4, figsize=(15, 10.5), squeeze=False)
    vmax = 7
    for r, (s, cw) in enumerate(SETTINGS["sa"]):
        for c, (mode, w) in enumerate(VARIANTS["sa"]):
            ax = axes[r, c]
            Z = np.zeros((len(RELS_SA), len(QS_SA)))
            for i, rel in enumerate(RELS_SA):
                for j, q in enumerate(QS_SA):
                    m = get(s, cw, mode, w, q, rel)
                    Z[i, j] = len(m["lost"]) if kind == "total" else len(brl(m))
                    same = q > 0 and m["lost"] == get(s, cw, mode, w, 0, rel)["lost"]
                    txt = f"{int(Z[i, j])}" if kind == "total" else ("\n".join(brl(m)) or "-")
                    col = "white" if Z[i, j] > 0.55 * vmax else INK
                    ax.text(j, i, txt, ha="center", va="center", fontsize=6.5 if kind == "brazil" else 9, color=col,
                            fontweight="normal" if same or q == 0 else "bold")
            ax.imshow(Z, cmap="Blues", vmin=0, vmax=vmax, aspect="auto", origin="lower")
            ax.set_xticks(range(len(QS_SA)), [f"{q:g}" for q in QS_SA], fontsize=8)
            ax.set_yticks(range(len(RELS_SA)), [f"{x:g}" for x in RELS_SA], fontsize=8)
            ax.tick_params(length=0)
            for sp in ax.spines.values():
                sp.set_visible(False)
            ax.set_title(f"{mode} w {w:g}   (strength {s:g}, cw {cw:g})", fontsize=9, color=INK)
            if c == 0:
                ax.set_ylabel("release", fontsize=9)
            if r == 2:
                ax.set_xlabel("q (floor)", fontsize=9)
    what = "number of lost neighbor pairs" if kind == "total" else "Brazil's lost neighbor pairs (count as color)"
    fig.suptitle(f"South America: {what} over release x q. Column q = 0 is the run without a floor; "
                 "bold: lost set differs from q = 0 at the same release", fontsize=10, color=INK)
    fig.tight_layout()
    fig.savefig(f"{FIG}/sa_heat_{kind}.png", dpi=110)
    plt.close(fig)


def lines():
    fig, axes = plt.subplots(3, 4, figsize=(14, 9), sharey="row", squeeze=False)
    for r, (s, cw) in enumerate(SETTINGS["sa"]):
        for c, (mode, w) in enumerate(VARIANTS["sa"]):
            ax = axes[r, c]
            for q, col, mk in zip((0.0, 0.5, 1.0), SERIES, ("o", "s", "^")):
                y = [len(get(s, cw, mode, w, q, rel)["lost"]) for rel in RELS_SA]
                ax.plot(RELS_SA, y, color=col, lw=2, marker=mk, ms=7, label=f"q {q:g}", alpha=0.9)
            ax.set_title(f"{mode} w {w:g}   (strength {s:g}, cw {cw:g})", fontsize=9, color=INK)
            ax.grid(color="#e5e5e5", lw=0.6)
            for sp in ("top", "right"):
                ax.spines[sp].set_visible(False)
            ax.tick_params(labelsize=8, colors=MUTED)
            if c == 0:
                ax.set_ylabel("lost neighbor pairs", fontsize=9)
            if r == 2:
                ax.set_xlabel("release", fontsize=9)
    axes[0, -1].legend(fontsize=8, frameon=False, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    fig.suptitle("South America: lost neighbor pairs vs release at q = 0 (no floor), 0.5 and 1", fontsize=10)
    fig.tight_layout()
    fig.savefig(f"{FIG}/sa_lost_vs_release.png", dpi=110)
    plt.close(fig)


def draw(ax, g, nb):
    for i, geom in enumerate(g):
        col = "#c0392b" if i == BR else ("#7fb3e6" if i in nb else "#dddddd")
        for p in shapely.get_parts(geom):
            x, y = p.exterior.xy
            ax.fill(x, y, color=col, lw=0)
            ax.plot(x, y, color="#333333", lw=0.4)
        c = geom.representative_point() if i != 2 else None
        if c is not None and geom.area > 0:
            ax.text(c.x, c.y, NAMES[i], fontsize=5.5, ha="center", va="center", color=INK)
    main = [max(shapely.get_parts(geom), key=lambda p: p.area) for geom in g]
    x0, y0, x1, y1 = shapely.total_bounds(np.asarray(main, dtype=object))
    pad = 0.03 * max(x1 - x0, y1 - y0)
    ax.set_xlim(x0 - pad, x1 + pad)
    ax.set_ylim(y0 - pad, y1 + pad)
    ax.set_aspect("equal")
    ax.axis("off")


def maps():
    sel = {
        (1.0, 0.0): [("none", 0, 0, 0.02), ("none", 0, 0, 0.05), ("none", 0, 0, 0.12), ("none", 0, 0, 0.2),
                     ("quad", 8.0, 1.0, 0.02), ("quad", 32.0, 1.0, 0.05), ("lin", 1.0, 1.0, 0.05),
                     ("lin", 1.0, 1.0, 0.12)],
        (1.0, 3.0): [("none", 0, 0, 0.05), ("none", 0, 0, 0.12), ("none", 0, 0, 0.2), ("lin", 1.0, 1.0, 0.12),
                     ("lin", 2.0, 1.0, 0.12), ("quad", 8.0, 1.0, 0.12), ("quad", 32.0, 1.0, 0.08),
                     ("quad", 32.0, 0.75, 0.05)],
        (0.6, 30.0): [("none", 0, 0, 0.05), ("none", 0, 0, 0.08), ("none", 0, 0, 0.12), ("none", 0, 0, 0.2),
                      ("lin", 1.0, 1.0, 0.08), ("quad", 32.0, 1.0, 0.08), ("lin", 2.0, 1.0, 0.12),
                      ("quad", 8.0, 1.0, 0.2)],
    }
    for (s, cw), cells in sel.items():
        fig, axes = plt.subplots(2, 4, figsize=(11, 7.6))
        for ax, (mode, w, q, rel) in zip(axes.flat, cells):
            r = pickle.load(open(f"{H}/data/runs/sa_{s:g}_{cw:g}_{mode}_{w:g}_{q:g}_{rel:g}.pkl", "rb"))
            g = shapely.from_wkb(r["wkb"])
            m = get(s, cw, mode, w, q, rel)
            nb = {b if a == BR else a for a, b in m["pl"] if BR in (a, b)}
            draw(ax, g, nb)
            lab = "no floor" if mode == "none" else f"{mode} w {w:g}, q {q:g}"
            ax.set_title(f"release {rel:g}, {lab}\nBrazil lost: {','.join(brl(m)) or '-'}; share {m['f'][BR]:.2f}",
                         fontsize=8, color=INK)
        fig.suptitle(f"South America, strength {s:g}, coast weight {cw:g}: Brazil (red) and its output neighbors "
                     "(blue)", fontsize=10)
        fig.tight_layout()
        fig.savefig(f"{FIG}/sa_maps_{s:g}_{cw:g}.png", dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    heatmaps("total")
    heatmaps("brazil")
    lines()
    maps()
