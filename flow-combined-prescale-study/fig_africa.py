"""Southern Africa on the sphere, each panel in an equal-area projection centered on South Africa, at one scale."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely, pyproj
import make_figures as M
from carto_flow.data import load_world

names = list(load_world()["name"].values)
AFRICA = set(load_world().query("continent == 'Africa'")["name"])
runs = [("Input", "log_poly", 0), ("Library as it is", "off", 1), ("By polygon, log", "log_poly", 1),
        ("By polygon, log, shape-keeping field", "log_poly_keep", 1)]
fig, axs = plt.subplots(1, 4, figsize=(20, 6.4))
for ax, (title, key, side) in zip(axs, runs, strict=True):
    g = pickle.load(open(f"sphere_{key}.pkl", "rb"))[side]
    s = shapely.make_valid(g[names.index("South Africa")])
    c = max(shapely.get_parts(s), key=lambda p: p.area).centroid
    t = pyproj.Transformer.from_crs("EPSG:4326", f"+proj=laea +lon_0={c.x} +lat_0={c.y}", always_xy=True)
    keep = [i for i, n in enumerate(names) if n in AFRICA]
    out = [shapely.transform(shapely.make_valid(shapely.segmentize(g[i], 1.0)), lambda q: np.column_stack(t.transform(q[:, 0], q[:, 1]))) for i in keep]
    M.draw(ax, out, ["#31a354" if names[i] == "South Africa" else "#9ecae1" for i in keep], lw=0.4)
    ax.set_xlim(-4.5e6, 4.5e6); ax.set_ylim(-3e6, 6e6); ax.set_title(title, fontsize=12); ax.set_xticks([]); ax.set_yticks([])
plt.tight_layout(); plt.savefig("africa.png", dpi=80)
