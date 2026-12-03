"""Figures of round 2, final set: input, round 2, local1, raw+coast (500 nodes), raw+coast and smooth with node limit 1 and cuts, smooth (500)."""
import pickle
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MplPolygon

import common as K
import study2 as S

ORDER = ["round2", "local1", "raw+coast", "raw+coast+cuts", "smooth+cuts", "smooth"]
NAMES = {"round2": "round-2 search", "local1": "local1 (equal-area targets)", "raw": "(a) raw", "raw+coast": "(b) raw + coast, node limit 500",
         "smooth": "(c) smoothed + coast, node limit 500", "partial": "partial morph 0.5 + coast", "raw+coast+cuts": "(b) raw + coast, node limit 1, cuts", "smooth+cuts": "(c) smoothed + coast, node limit 1, cuts"}

for case in sys.argv[1:] or K.DEV + K.HOLDOUT:
    data = K.load(case)
    ex = K.run_existing(data)
    res = pickle.loads((K.HERE / "cache" / f"{case}_s2.pkl").read_bytes())
    geoms = K.R.C.unit_geometries(data)
    col = K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))
    fig, axs = plt.subplots(2, 4, figsize=(24, 12.5))
    axs = axs.ravel()
    ax = axs[0]
    for i, g in enumerate(geoms):
        for p in getattr(g, "geoms", [g]):
            ax.add_patch(MplPolygon(np.asarray(p.exterior.coords), fc=col[i], ec="k", lw=0.4))
        c = g.representative_point()
        ax.text(c.x, c.y, data["labels"][i], ha="center", va="center", fontsize=6)
    ax.autoscale_view(); ax.set_aspect("equal"); ax.axis("off"); ax.set_title(f"{case}: input", fontsize=10)
    lat = {k: ex["round2"][:2] if k == "round2" else ex["tiles"][:2] for k in ORDER}
    box = np.array([shapely.union_all([lat[k][1].polygons[i] for i in res[k][0]]).bounds for k in ORDER])
    lo, hi = box[:, :2].min(0), box[:, 2:].max(0); pad = 0.04 * (hi - lo).max()
    for ax, k in zip(axs[1:], ORDER):
        mp, tr = lat[k]
        T, dt, m = res[k]
        u = np.full(len(mp.cen), -1); u[T] = np.arange(mp.n)
        sec = "" if not np.isfinite(dt) else f" ({dt:.1f} s)"
        title = f"{case}: {NAMES[k]}{sec}\n{S.fmt(m)}"
        K.R.C.draw(ax, u, tr, mp.geoms, data["labels"], title, 7)
        ax.set_title(title, fontsize=8)
        ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad); ax.set_aspect("equal"); ax.axis("off")
    axs[-1].axis("off")
    plt.tight_layout()
    plt.savefig(K.HERE / f"fig3_{case}.png", dpi=65)
    plt.close(fig)
