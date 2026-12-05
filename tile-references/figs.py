import pickle
import numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MP
import common as K
import common_ref as C

rs = C.refs()
for name in dict.fromkeys(r["scenario"] for r in rs):
    c = C.Case(name, [r for r in rs if r["scenario"] == name])
    refk = [k for k in c.L if k.startswith("ref")]
    cols = [("original", None)] + [(k, k) for k in refk] + [("round2", "round2"), ("b", "b"), ("c", "c")]
    geoms = c.inp.geoms
    colors = K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))
    lab = c.data["labels"]
    ncol = 3; nrow = int(np.ceil(len(cols) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(21, 6.4 * nrow), squeeze=False)
    used = np.vstack([c.mp.cen[T] for T in c.L.values()])
    half = np.ptp(used, axis=0) / 2 + 1.5 * c.mp.step
    titles = {"round2": "rule search (round 2)", "b": "(b) original map + coast", "c": "(c) smoothed morph + coast", "original": "original map"}
    for ax in axes.flat:
        ax.axis("off")
    for ax, (t, k) in zip(axes.flat, cols):
        if k is None:
            for i, g in enumerate(geoms):
                for p in shapely.get_parts(g):
                    ax.add_patch(MP(np.asarray(p.exterior.coords), fc=colors[i], ec="white", lw=0.5))
                p = g.representative_point(); ax.text(p.x, p.y, lab[i], ha="center", va="center", fontsize=6.5)
            b = shapely.total_bounds(geoms); mid = (b[:2] + b[2:]) / 2
            h = np.maximum((b[2:] - b[:2]) / 2 * 1.03, 0)
        else:
            T = c.L[k]
            for i, u in enumerate(T):
                ax.add_patch(MP(np.asarray(c.tr.polygons[u].exterior.coords), fc=colors[i], ec="white", lw=1.0))
                ax.text(*c.mp.cen[u], lab[i], ha="center", va="center", fontsize=7)
            P = c.mp.cen[T]; mid = (P.min(0) + P.max(0)) / 2; h = half
        ax.set_xlim(mid[0] - h[0], mid[0] + h[0]); ax.set_ylim(mid[1] - h[1], mid[1] + h[1]); ax.set_aspect("equal")
        ax.set_title(titles.get(t, f"your reference {t[3:]}"), fontsize=13)
    fig.suptitle(name, fontsize=15)
    fig.tight_layout(); fig.savefig(C.HERE / f"fig_{name}.png", dpi=80); plt.close(fig)
    print(name, flush=True)
