"""Layouts before and after the shorter annealing schedule, for the maps that differ (run from the 215 checkout)."""
import pickle, sys, warnings
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MP
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tile-quality"))
import harness as H
import carto_flow.symbol_cartogram.layouts.tiles._single as S
from carto_flow.data import load_us_census
warnings.filterwarnings("ignore")

def counties(n):
    g = load_us_census(level="county", population=True, contiguous_only=True, simplify=1000).to_crs("ESRI:102003")
    g = g.iloc[np.argsort(g.geometry.centroid.x.values, kind="stable")].iloc[:n].reset_index(drop=True)
    return dict(gdf=g, mode="plain")

old, new = (pickle.load(open(HERE / f"layouts_{k}.pkl", "rb")) for k in ("20k", "12k"))
for key, name, data in [("states", "states", H.load("states")), ("n500", "counties500", counties(500))]:
    seen = []
    solve = S.assign_single
    S.assign_single = lambda *a: seen.append((a[0], solve(*a))) or seen[-1][1]
    got, tr, _, _ = H.run(data)
    S.assign_single = solve
    pieces, current = seen[-1]  # the layouts are saved in the order of these
    assert np.array_equal(current, new[key][0])
    rows = list(data["gdf"].geometry)
    row = [max(range(len(rows)), key=lambda i: rows[i].intersection(p).area if rows[i].intersects(p) else -1.0) for p in pieces]
    assert len(set(row)) == len(rows) == len(pieces)
    geoms = list(pieces)
    cen = np.array([g.centroid.coords[0] for g in geoms])
    u = (cen - cen.min(0)) / np.ptp(cen, axis=0)
    col = np.c_[0.35 + 0.55 * u[:, 0], 0.4 + 0.45 * u[:, 1], 0.85 - 0.45 * u[:, 0]]
    label = None
    if key == "states":
        column = next(c for c in ("State Abbreviation", "Abbreviation", "STUSPS", "State Name", "NAME", "name") if c in data["gdf"].columns)
        label = [str(data["gdf"][column].iloc[i])[:5] for i in row]
    pairs = [(a, b) for a, b, _ in H.find_bordering_pairs(geoms)]
    adj = tr.adjacency.tocsr()
    moved = np.flatnonzero(old[key][0] != new[key][0])
    fig, axes = plt.subplots(1, 3, figsize=(24, 9))
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            axes[0].add_patch(MP(np.asarray(p.exterior.coords), fc=col[i], ec="black" if i in moved else "white", lw=1.2 if i in moved else 0.3))
    b = shapely.total_bounds(geoms); axes[0].set_xlim(b[0], b[2]); axes[0].set_ylim(b[1], b[3]); axes[0].set_title("input (outlined: regions that change tile)")
    kept = []
    for ax, res, what in zip(axes[1:], (old, new), ("20,000 moves", "12,000 moves, ending warmer")):
        tiles, m = res[key]
        for i, t in enumerate(tiles):
            ax.add_patch(MP(np.asarray(tr.polygons[t].exterior.coords), fc=col[i], ec="black" if i in moved else "white", lw=1.4 if i in moved else 0.4, zorder=2 if i in moved else 1))
            if label:
                ax.annotate(label[i], tr.centers[t], ha="center", va="center", fontsize=8, zorder=3)
        ax.autoscale_view()
        ax.set_title(f"{what}: pairs touching {m['kept']}/{m['pairs']}, false contacts {m['false']}, holes {m['holes']}")
        kept.append({p for p in pairs if adj[tiles[p[0]], tiles[p[1]]] != 0})
    for ax in axes:
        ax.set_aspect("equal"); ax.axis("off")
    fig.suptitle(f"{name}: {len(moved)} of {len(geoms)} regions change tile"); fig.tight_layout(); fig.savefig(HERE / f"fig_stop_{name}.png", dpi=90); plt.close(fig)
    show = lambda s: sorted((label[a], label[b]) for a, b in s) if label else len(s)
    print(name, "moved", len(moved), "newly lost", show(kept[0] - kept[1]), "regained", show(kept[1] - kept[0]), "metrics", old[key][1], new[key][1], flush=True)
