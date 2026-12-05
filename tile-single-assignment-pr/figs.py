"""Before (draft PR 210), the integer program tried first on this branch, the annealing, and the hand-drawn references, one figure per map."""
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP
from matplotlib.patches import RegularPolygon

import common as K

HERE = Path(__file__).parent
store = pickle.loads((HERE / "new_cells.pkl").read_bytes())
milp = pickle.loads((HERE / "milp_cells.pkl").read_bytes())
step = pickle.loads((HERE / "step_cells.pkl").read_bytes())
for name, cells in store.items():
    cells = dict(cells, milp=milp[name]["new"], step=step[name]["new"])
    data = K.load(name)
    geoms = K.R.C.unit_geometries(data)
    col = K.R.C.colors(np.array([g.centroid.coords[0] for g in geoms]))
    lab = data["labels"]
    refs = sorted(k for k in cells if k.startswith("ref"))
    cols = [("original", None), ("before (210)", "tiles"), ("integer program (earlier)", "milp"), ("annealing, free below 90 (earlier)", "step"), ("annealing, graded direction (this PR)", "new")] + [
        (f"hand-drawn reference {k[3:]}", k) for k in refs]
    xy = {k: np.c_[v[:, 0] + v[:, 1] / 2, -v[:, 1] * np.sqrt(3) / 2] for k, v in cells.items()}
    half = max((np.ptp(xy[k], axis=0) for _, k in cols if k), key=lambda p: p.sum()) / 2 + 1.2
    half = np.max([np.ptp(xy[k], axis=0) for _, k in cols if k], axis=0) / 2 + 1.2
    ncol = 3
    nrow = int(np.ceil(len(cols) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(7 * ncol, 6.2 * nrow), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, (title, k) in zip(axes.flat, cols):
        if k is None:
            for i, g in enumerate(geoms):
                for p in shapely.get_parts(g):
                    ax.add_patch(MP(np.asarray(p.exterior.coords), fc=col[i], ec="white", lw=0.5))
                p = g.representative_point(); ax.text(p.x, p.y, lab[i], ha="center", va="center", fontsize=6.5)
            b = shapely.total_bounds(geoms)
            ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
        else:
            P = xy[k]; mid = (P.min(0) + P.max(0)) / 2
            for i, p in enumerate(P):
                ax.add_patch(RegularPolygon(p, 6, radius=1 / np.sqrt(3), fc=col[i], ec="white", lw=1))
                ax.text(*p, lab[i], ha="center", va="center", fontsize=7)
            ax.set_xlim(mid[0] - half[0], mid[0] + half[0]); ax.set_ylim(mid[1] - half[1], mid[1] + half[1])
        ax.set_aspect("equal"); ax.set_title(title, fontsize=13)
    fig.suptitle(name, fontsize=15)
    fig.tight_layout(); fig.savefig(HERE / f"fig_{name}.png", dpi=80); plt.close(fig)
    print(name, flush=True)
