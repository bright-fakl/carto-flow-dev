"""Side-by-side before (origin/main) / after (patch) figures, 150 dpi.  Satellite cells get a thick red outline."""

import pickle
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "measurements/c7"
base = pickle.load(open(D / "data/fig_base.pkl", "rb"))
patch = pickle.load(open(D / "data/fig_patch.pkl", "rb"))
cmap = plt.get_cmap("tab20")
TITLE = {"europe": "Europe, 6 k-means groups (seed 2), online repair", "us_states": "US states, 12 k-means groups (seed 0), post-hoc repair"}


def draw(ax, data, title):
    wkb, grp, nleft, sats = data
    for i, (w, gi) in enumerate(zip(wkb, grp)):
        geom = shapely.from_wkb(w)
        for poly in getattr(geom, "geoms", [geom]):
            if poly.is_empty or poly.geom_type != "Polygon":
                continue
            verts, codes = [], []
            for ring in [poly.exterior, *poly.interiors]:
                xy = list(ring.coords)
                verts += xy
                codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
            bad = i in sats
            ax.add_patch(PathPatch(MPath(verts, codes), fc=cmap(gi % 20), ec="red" if bad else "white", lw=2.2 if bad else 0.4))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{title}\nsatellite cells left: {nleft}", fontsize=9)


for key in base:
    fig, axs = plt.subplots(1, 2, figsize=(11, 5.2))
    for ax in axs:
        ax.set_xlim(*(0, 1))
    draw(axs[0], base[key], "origin/main")
    draw(axs[1], patch[key], "with path pruning + satellite fix")
    for ax in axs:
        ax.relim()
    allw = [shapely.from_wkb(w) for w in base[key][0]]
    minx = min(g.bounds[0] for g in allw); maxx = max(g.bounds[2] for g in allw)
    miny = min(g.bounds[1] for g in allw); maxy = max(g.bounds[3] for g in allw)
    for ax in axs:
        ax.set_xlim(minx, maxx); ax.set_ylim(miny, maxy)
    fig.suptitle(TITLE[key], fontsize=10)
    fig.tight_layout()
    fig.savefig(D / f"fig_{key}_before_after.png", dpi=150)
    print(key, base[key][2], patch[key][2])
