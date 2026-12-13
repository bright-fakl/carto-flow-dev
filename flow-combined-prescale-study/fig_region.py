"""North America and Russia: B with push, without and with a coast scaling field for Canada and Russia."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import shapely
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
C = next(iter(b.load("world")))
load = lambda f: pickle.load(open(f, "rb"))[0]
N = C["names"]
COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Greenland": "#31a354"}
fc = [COLORS.get(n, "#9ecae1") for n in N]
panels = [("Input", C["geoms"]), ("B with push, no region field", load("strength_within_1_1.pkl"))]
for d, p in ((500, 0), (500, 1), (1500, 0), (1500, 1)):
    f = f"region_{d}_{p}.pkl"
    if os.path.exists(f):
        panels.append((f"full strength {d} km from land borders, {'each island about its own center' if p else 'about the country center'}", load(f)))
fig, axs = plt.subplots(len(panels), 2, figsize=(19, 4.6 * len(panels)))
for (title, G), row in zip(panels, axs, strict=True):
    for ax, name, others in zip(row, ("Canada", "Russia"), (("United States of America", "Greenland"), ("China",)), strict=True):
        M.draw(ax, G, fc, lw=0.25)
        x0, y0, x1, y1 = G[N.index(name)].bounds
        pad = 0.08 * (x1 - x0)
        ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - 3 * pad, y1 + pad)
        ax.set_title(f"{name}: {title}", fontsize=11)
plt.tight_layout(); plt.savefig("region.png", dpi=75)
