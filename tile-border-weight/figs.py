"""One figure per changed map: input, the three border weights and the hand-drawn references."""
import pickle, sys, warnings
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP
from matplotlib.patches import RegularPolygon
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tile-quality"))
import harness as H, direction as Di
import common as K
warnings.filterwarnings("ignore")
V = ("shorter", "mean", "geometric", "longer")
TITLE = dict(shorter="shorter outline (215)", mean="mean of both shares", geometric="geometric mean of outlines", longer="longer outline")
cells = {v: pickle.loads((HERE / f"cells_{v}.pkl").read_bytes()) for v in V}
runs = {v: pickle.loads((HERE / f"{v}.pkl").read_bytes()) for v in V}
for name in H.PLAIN:
    if all(np.array_equal(runs[v][name], runs["shorter"][name]) for v in V):
        continue
    panels = [("original", None)]
    if name in cells["shorter"]:
        data = K.load(name)
        geoms = K.R.C.unit_geometries(data)
        lab = [str(x) for x in data["labels"]]
        def xy(c):
            return np.c_[c[:, 0] + c[:, 1] / 2, -c[:, 1] * np.sqrt(3) / 2]
        panels += [(TITLE[v], xy(cells[v][name]["new"])) for v in V]
        c = cells["shorter"][name]
        panels += [(f"hand-drawn reference {k[3:]}", xy(c[k])) for k in sorted(c) if k.startswith("ref")]
    else:
        data = H.load(name)
        gdf = data["gdf"]
        geoms = list(gdf.geometry)
        col = next((x for x in ("County Name", "NAMELSAD", "Name", "name", "District") if x in gdf.columns), None)
        lab = [str(i) if col is None else str(gdf[col].iloc[i])[:6] for i in range(len(gdf))]
        tr = H.run(data)[1]
        panels += [(TITLE[v], Di.positions(runs[v][name], tr)) for v in V]
    cen = np.array([g.centroid.coords[0] for g in geoms])
    u = (cen - cen.min(0)) / np.ptp(cen, axis=0)
    col = np.c_[0.35 + 0.55 * u[:, 0], 0.4 + 0.45 * u[:, 1], 0.85 - 0.45 * u[:, 0]]
    half = np.max([np.ptp(p, axis=0) for _, p in panels[1:]], axis=0) / 2 + 1.2
    ncol = 3
    nrow = int(np.ceil(len(panels) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(6.5 * ncol, 5.6 * nrow), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, (title, P) in zip(axes.flat, panels):
        if P is None:
            for i, g in enumerate(geoms):
                for p in shapely.get_parts(g):
                    ax.add_patch(MP(np.asarray(p.exterior.coords), fc=col[i], ec="white", lw=0.5))
                p = g.representative_point(); ax.text(p.x, p.y, lab[i], ha="center", va="center", fontsize=6.5)
            b = shapely.total_bounds(geoms)
            ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3])
        else:
            mid = (P.min(0) + P.max(0)) / 2
            for i, p in enumerate(P):
                ax.add_patch(RegularPolygon(p, 6, radius=1 / np.sqrt(3), fc=col[i], ec="white", lw=1))
                ax.text(*p, lab[i], ha="center", va="center", fontsize=7)
            ax.set_xlim(mid[0] - half[0], mid[0] + half[0]); ax.set_ylim(mid[1] - half[1], mid[1] + half[1])
        ax.set_aspect("equal"); ax.set_title(title, fontsize=13)
    fig.suptitle(name, fontsize=15)
    fig.tight_layout(); fig.savefig(HERE / f"fig_{name.replace(':', '_').replace(' ', '_')}.png", dpi=80); plt.close(fig)
    print(name, flush=True)
