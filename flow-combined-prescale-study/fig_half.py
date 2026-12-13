"""Scaling strength 0.5 against the library and strength 1: North America, US, and the world flat and on the sphere."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely, pyproj
import make_figures as M
from carto_flow.data import load_world

COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Mexico": "#1b9e77", "Greenland": "#31a354", "Antarctica": "#d95f0e", "Alaska": "#e34a9b", "Hawaii": "#de2d26"}
load = lambda f: pickle.load(open(f, "rb"))


def draw(ax, geoms, names):
    M.draw(ax, geoms, [COLORS.get(n, "#9ecae1") for n in names], lw=0.3); ax.autoscale_view(); ax.set_xticks([]); ax.set_yticks([])


cols = ["Input", "Library as it is", "Full strength (1)", "Half strength (0.5)"]
fig, axs = plt.subplots(2, 4, figsize=(20, 9.5))
for row, case in zip(axs, ("namerica", "us"), strict=True):
    runs = [load(f"half_{case}_{k}.pkl") if os.path.exists(f"half_{case}_{k}.pkl") else None for k in ("0", "1", "0.5")]
    ref = next(r for r in runs if r)
    for i, (ax, title) in enumerate(zip(row, cols, strict=True)):
        r = ref if i == 0 else runs[i - 1]
        if r:
            draw(ax, r[0] if i == 0 else r[1], r[2])
        ax.set_title(f"{'North America' if case == 'namerica' else 'US'}: {title.lower() if i else 'input'}", fontsize=12)
plt.tight_layout(); plt.savefig("half_regions.png", dpi=75)

df = load_world(); names = list(df["name"].values)
moll = pyproj.Transformer.from_crs("EPSG:4326", "ESRI:54035", always_xy=True)
sph = lambda g: [shapely.transform(shapely.make_valid(shapely.segmentize(x, 1.0)), lambda q: np.column_stack(moll.transform(q[:, 0], np.clip(q[:, 1], -90, 90)))) for x in g]
fig, axs = plt.subplots(2, 4, figsize=(28, 9))
flat = [load("half_world_1.pkl")[0], load("gstep_world_off.pkl")[0], load("half_world_1.pkl")[1], load("half_world_0.5.pkl")[1]]
s1, s5, off = load("sphere_log_poly_keep_follow2000.pkl"), load("sphere_log_poly_keep_follow2000_strength0.5.pkl"), load("sphere_off.pkl")
for row, label, runs in ((axs[0], "Flat", flat), (axs[1], "Sphere", [sph(s1[0]), sph(off[1]), sph(s1[1]), sph(s5[1])])):
    for ax, title, g in zip(row, cols, runs, strict=True):
        draw(ax, g, names); ax.set_title(f"{label}: {title.lower()}", fontsize=13)
plt.tight_layout(); plt.savefig("half_world.png", dpi=70)
