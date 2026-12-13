"""East Asia in the input and in test 31's results, each panel centered on Taiwan at one scale."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import shapely
import bench as b, make_figures as M
COLORS = {"China": "#fdae6b", "Japan": "#de2d26", "Taiwan": "#000000", "Philippines": "#31a354", "Russia": "#756bb1"}
W = next(iter(b.load("world")))
fig, axs = plt.subplots(1, 5, figsize=(22, 5.2))
for ax, (key, title) in zip(axs, (("input", "Input"), ("off", "Library as it is"), ("full", "Input unchanged"), ("ratio", "Share removed, ratio"), ("log", "Share removed, log")), strict=True):
    g = W["geoms"] if key == "input" else pickle.load(open(f"gstep_world_{key}.pkl", "rb"))[0]
    M.draw(ax, g, [COLORS.get(n, "#9ecae1") for n in W["names"]], lw=0.3)
    c = shapely.make_valid(g[W["names"].index("Taiwan")]).centroid
    ax.set_xlim(c.x - 2.6e6, c.x + 2.6e6); ax.set_ylim(c.y - 2.6e6, c.y + 2.6e6); ax.set_title(title, fontsize=11)
plt.tight_layout(); plt.savefig("taiwan.png", dpi=80)
