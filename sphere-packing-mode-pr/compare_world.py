"""World: expansion variants of the sphere symbol layouts."""
import sys, warnings, numpy as np, shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
warnings.simplefilter("ignore")
from carto_flow import create_symbol_cartogram, plot_globe
from carto_flow.data import load_world
from carto_flow.symbol_cartogram.layouts.packing import PackingLayout
from carto_flow.symbol_cartogram.layouts import _sphere as sp
import os
S = sys.argv[1]
world = load_world()
starts = sp._region_centers(np.asarray(sp.to_sphere_input(world).geometry.values, dtype=object))
def unit(ll):
    lon, lat = np.radians(ll).T
    return np.c_[np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)]
o = unit(starts)
geo = world.geometry.buffer(0.05)
i, j = geo.sindex.query(geo, predicate="intersects"); keep = i < j; i, j = i[keep], j[keep]
LAYOUTS = {"packing, compactness=0": lambda: PackingLayout(compactness=0), "packing, default": lambda: "packing", "centroid": lambda: "centroid"}
results = {}
print("| layout | expansion | moved from start: median / 90th pct / max (deg) | land neighbors touching | overlapping pairs left |")
print("|---|---|---|---|---|")
for lname, make in LAYOUTS.items():
    for mode in ("none", "global", "local"):
        os.environ["SPHERE_EXPANSION"] = mode
        r = create_symbol_cartogram(world, "pop_est", layout=make(), projection="sphere", show_progress=False)
        lr = r.layout_result
        v = unit(sp._from_plane(np.array([t.position for t in lr.transforms])))
        f = r.to_geodataframe()
        # angular radius from the area of the drawn symbol
        area = f.to_crs("ESRI:54034").geometry.area.to_numpy()
        rad = np.asarray(lr.sizes) / sp.RADIUS
        moved = np.degrees(np.arccos(np.clip((v*o).sum(1), -1, 1)))
        d = np.arccos(np.clip(v @ v.T, -1, 1))
        touch = np.mean(d[i, j] < 1.05*(rad[i]+rad[j]))
        a, b = np.triu_indices(len(v), 1)
        over = int((d[a, b] < (rad[a]+rad[b])*0.99).sum())
        results[lname, mode] = r
        print(f"| {lname} | {mode} | {np.median(moved):.1f} / {np.percentile(moved, 90):.1f} / {moved.max():.1f} | {touch:.0%} | {over} |", flush=True)
views = [(20, 15), (100, 30), (-80, 10)]
for k, lname in enumerate(LAYOUTS):
    fig, axes = plt.subplots(3, len(views), figsize=(12, 12.6))
    for row, mode in zip(axes, ("none", "global", "local")):
        for ax, view in zip(row, views):
            base = plot_globe(world, "#e0e0e0", ax=ax, view=view)
            plot_globe(results[lname, mode], "pop_est", ax=base.ax, view=view, norm="log", legend=False)
            ax.set_title(f"{lname}, expansion: {mode}", fontsize=9)
    fig.tight_layout(); fig.savefig(f"{S}/fig_world_{k}.png", dpi=80); plt.close(fig)
