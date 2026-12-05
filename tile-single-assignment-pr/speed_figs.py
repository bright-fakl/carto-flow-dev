"""Layouts at 50,000 and 20,000 moves per region, for inputs whose result differs (run from the 215 checkout)."""
import sys, warnings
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

def districts():
    d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000)
    return dict(gdf=d.to_crs("ESRI:102003").reset_index(drop=True), mode="plain")

H.run(H.load("pa"))
for name, data in [("europe", H.load("europe")), ("co_Washington", H.load("co:Washington")), ("districts", districts()), ("counties500", counties(500))]:
    geoms = list(data["gdf"].geometry)
    cen = np.array([g.centroid.coords[0] for g in geoms])
    u = (cen - cen.min(0)) / np.ptp(cen, axis=0)
    col = np.c_[0.35 + 0.55 * u[:, 0], 0.4 + 0.45 * u[:, 1], 0.85 - 0.45 * u[:, 0]]
    fig, axes = plt.subplots(1, 3, figsize=(21, 7))
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            axes[0].add_patch(MP(np.asarray(p.exterior.coords), fc=col[i], ec="white", lw=0.3))
    b = shapely.total_bounds(geoms); axes[0].set_xlim(b[0], b[2]); axes[0].set_ylim(b[1], b[3]); axes[0].set_title("input")
    lost = []
    for ax, moves in zip(axes[1:], (50_000, 20_000)):
        S._MOVES = moves
        got, tr, dt, _ = H.run(data)
        m = H.measure(data, got, tr)
        for t in np.flatnonzero(got >= 0):
            ax.add_patch(MP(np.asarray(tr.polygons[t].exterior.coords), fc=col[got[t]], ec="white", lw=0.5))
        if name.startswith(("europe", "co_")):
            col_ = next(c for c in ("iso_a3", "adm0_a3", "NAME", "name", "County Name") if c in data["gdf"].columns)
            lab = [str(v)[:5] for v in data["gdf"][col_]]
            for t in np.flatnonzero(got >= 0):
                ax.annotate(lab[got[t]], tr.centers[t], ha="center", va="center", fontsize=7)
            pairs = {(lab[a], lab[b]) for a, b, _ in H.find_bordering_pairs(list(data["gdf"].geometry))}
            used = {got[t]: t for t in np.flatnonzero(got >= 0)}
            adj = tr.adjacency.tocsr()
            lost.append({(lab[a], lab[b]) for a, b, _ in H.find_bordering_pairs(list(data["gdf"].geometry)) if adj[used[a], used[b]] == 0})
        ax.autoscale_view()
        ax.set_title(f"{moves:,} moves per region: {dt:.0f} s, pairs touching {m['kept']}/{m['pairs']}, holes {m['holes']}")
        print(name, moves, round(dt, 1), m["kept"], m["pairs"], m["holes"], flush=True)
    if lost:
        print(name, "newly lost", sorted(lost[1] - lost[0]), "regained", sorted(lost[0] - lost[1]))
    for ax in axes:
        ax.set_aspect("equal"); ax.axis("off")
    fig.suptitle(name); fig.tight_layout(); fig.savefig(HERE / f"fig_speed_{name}.png", dpi=90); plt.close(fig)
