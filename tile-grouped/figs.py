"""Figures: default-compactness tiles against mosaic (and grid for tile_count), hexagons."""
import pickle
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP

import cases as K
from cases import C

PANELS = {"tile_count": ["grid", "mosaic", "tiles c=.25", "tiles default"],
          "group_by": ["mosaic", "tiles c=.25", "tiles default", "tiles c=1"]}
TITLES = {"seats": "US states, tiles = House seats (tile_count)", "europe-pop": "Europe, 150 tiles by population (tile_count)",
          "samerica-pop": "South America, 70 tiles by population (tile_count)", "districts": "432 congressional districts (group_by state)",
          "divisions": "49 states (group_by census division)", "newengland": "New England counties (group_by state)"}

for case in sys.argv[1:] or K.CASES:
    data = K.load(case)
    geoms = K.geometries(data["gdf"])
    runs = pickle.loads((K.HERE / f"runs_{case}.pkl").read_bytes())
    grouped = data["mode"] == "group_by"
    group = data["group"] if grouped else np.arange(len(geoms))
    units = [shapely.union_all([geoms[i] for i in np.flatnonzero(group == u)]) for u in range(group.max() + 1)]
    ucol = C.colors(np.array([g.centroid.coords[0] for g in units]))
    mcent = np.array([g.centroid.coords[0] for g in geoms])
    shade = C.colors(mcent)
    names = [n for n in PANELS[data["mode"]] if n in runs]
    fig, axes = plt.subplots(2, 3, figsize=(21, 13))
    for ax in axes.flat:
        ax.axis("off")
    # members of a group get the group color, lighter or darker by position inside the group
    color = np.array([ucol[group[i]] for i in range(len(geoms))])
    if grouped:
        for u in range(len(units)):
            m = np.flatnonzero(group == u)
            y = mcent[m] @ np.array([0.5, 1.0])
            f = (y - y.min()) / max(np.ptp(y), 1e-9)
            color[m] = np.clip(ucol[u][None] * (0.75 + 0.45 * f)[:, None], 0, 1)
    member = data.get("member") if grouped else None
    ax = axes.flat[0]
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            ax.add_patch(MP(np.asarray(p.exterior.coords), fc=color[i], ec="white", lw=0.2))
    for u, g in enumerate(units):
        for p in shapely.get_parts(g):
            ax.plot(*p.exterior.xy, color="k", lw=0.5)
        p = max(shapely.get_parts(g), key=lambda q: q.area).representative_point()
        ax.text(p.x, p.y, data["labels"][u], ha="center", va="center", fontsize=8, fontweight="bold")
    b = shapely.total_bounds(units)
    ax.set_xlim(b[0], b[2]); ax.set_ylim(b[1], b[3]); ax.set_aspect("equal"); ax.set_title("original", fontsize=13)
    for ax, name in zip(axes.flat[1:], names):
        got, tr = runs[name]
        used = np.flatnonzero(got >= 0)
        polys = tr.polygons
        for t in used:
            ax.add_patch(MP(np.asarray(polys[t].exterior.coords), fc=color[got[t]], ec="white", lw=0.5))
            if member:
                ax.text(*np.asarray(tr.centers)[t], member[got[t]], ha="center", va="center", fontsize=5.5)
        eps = 1e-3 * np.sqrt(polys[0].area)
        for u in range(len(units)):
            ts = used[group[got[used]] == u]
            if not len(ts):
                continue
            merged = shapely.union_all([polys[t].buffer(eps) for t in ts]).buffer(-eps)
            for p in shapely.get_parts(merged):
                ax.plot(*p.exterior.xy, color="k", lw=1.2)
            big = max(shapely.get_parts(merged), key=lambda q: q.area).representative_point()
            ax.text(big.x, big.y, data["labels"][u], ha="center", va="center", fontsize=8, fontweight="bold",
                    bbox=dict(fc="white", ec="none", alpha=0.6, pad=0.5))
        ub = shapely.total_bounds([polys[t] for t in used]); pad = 0.03 * max(ub[2] - ub[0], ub[3] - ub[1])
        ax.set_xlim(ub[0] - pad, ub[2] + pad); ax.set_ylim(ub[1] - pad, ub[3] + pad); ax.set_aspect("equal")
        ax.set_title(name, fontsize=13)
    fig.suptitle(TITLES[case], fontsize=15)
    fig.tight_layout(); fig.savefig(K.HERE / f"fig_{case}.png", dpi=85); plt.close(fig)
    print(case, flush=True)
