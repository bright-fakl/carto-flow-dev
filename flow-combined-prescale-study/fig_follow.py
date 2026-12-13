"""The sphere world with nearby landmasses riding along, and southern Africa with Madagascar."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely, pyproj
import make_figures as M
from carto_flow.data import load_world

COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Taiwan": "#000000", "Greenland": "#31a354", "Antarctica": "#d95f0e", "Madagascar": "#1b9e77", "South Africa": "#e6ab02"}
names = list(load_world()["name"].values)
runs = [("Input", "log_poly_keep", 0), ("Library as it is", "off", 1), ("Without riding along", "log_poly_keep", 1),
        ("Riding along, reach 2000 km", "log_poly_keep_follow2000", 1)]
world = pyproj.Transformer.from_crs("EPSG:4326", "ESRI:54035", always_xy=True)
fig = plt.figure(figsize=(20, 16.4))
grid = fig.add_gridspec(3, 4, height_ratios=[1, 1, 1.1])
for i, (title, key, side) in enumerate(runs):
    g = [shapely.make_valid(shapely.segmentize(x, 1.0)) for x in pickle.load(open(f"sphere_{key}.pkl", "rb"))[side]]
    ax = fig.add_subplot(grid[i // 2, 2 * (i % 2):2 * (i % 2) + 2])
    M.draw(ax, [shapely.transform(x, lambda q: np.column_stack(world.transform(q[:, 0], np.clip(q[:, 1], -90, 90)))) for x in g],
           [COLORS.get(n, "#9ecae1") for n in names], lw=0.25)
    ax.autoscale_view(); ax.set_title(title, fontsize=12)
    c = max(shapely.get_parts(g[names.index("South Africa")]), key=lambda p: p.area).centroid
    t = pyproj.Transformer.from_crs("EPSG:4326", f"+proj=laea +lon_0={c.x} +lat_0={c.y}", always_xy=True)
    keep = [j for j, n in enumerate(load_world()["continent"]) if n == "Africa"]
    ax = fig.add_subplot(grid[2, i])
    M.draw(ax, [shapely.transform(g[j], lambda q: np.column_stack(t.transform(q[:, 0], q[:, 1]))) for j in keep],
           [COLORS.get(names[j], "#9ecae1") for j in keep], lw=0.4)
    ax.set_xlim(-3.5e6, 5.5e6); ax.set_ylim(-3e6, 6e6); ax.set_title(title, fontsize=12); ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout(); plt.savefig("follow.png", dpi=80)
