"""Library morph with and without the outline density: whole maps, and Canada and Alaska up close."""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib.pyplot as plt, shapely
import geopandas as gpd
import bench as b, make_figures as M

W, U = next(iter(b.load("world"))), next(iter(b.load("us")))
world = pickle.load(open("outline_world_1024.pkl", "rb"))
us = pickle.load(open("outline_us_512.pkl", "rb"))
canada = next(regions for name, regions, part in W["shapes"] if name.startswith("Canada"))
colors = [plt.cm.tab20(i % 20) for i in range(400)]

radii = [0, 100e3, 300e3, 1000e3]
fig, axes = plt.subplots(3, 4, figsize=(20, 12), constrained_layout=True)
for col, r in enumerate(radii):
    out, info = world[r]
    title = "library" if r == 0 else f"outline, r = {r / 1e3:.0f} km"
    gpd.GeoSeries(out).plot(ax=axes[0, col], color=colors[: len(out)], edgecolor="black", linewidth=0.2)
    axes[0, col].set_title(f"{title}\n{info['status'].lower()}, mean error {info['mean_err']:.1f}%")
    part = gpd.GeoSeries([out[i] for i in canada])
    part.plot(ax=axes[1, col], color="#d88", edgecolor="black", linewidth=0.3)
    axes[1, col].set_title(f"Canada, shape score {info['shapes'].get('Canada', 0):.2f}")
for col, r in enumerate([0, 50e3, 150e3, 400e3]):
    out, info = us[r]
    title = "library" if r == 0 else f"outline, r = {r / 1e3:.0f} km"
    gpd.GeoSeries(out).plot(ax=axes[2, col], color=colors[: len(out)], edgecolor="black", linewidth=0.3)
    axes[2, col].set_title(f"{title}\nmean error {info['mean_err']:.1f}%, Alaska {info['shapes'].get('Alaska', 0):.2f}")
for ax in axes.flat:
    ax.set_aspect("equal"); ax.axis("off")
fig.savefig("outline.png", dpi=100)
