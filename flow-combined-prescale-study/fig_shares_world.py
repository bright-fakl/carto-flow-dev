"""World map after 2000 iterations: shares set by the neighbors, against scaling only."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
C = next(iter(b.load("world")))
res = pickle.load(open("shares_world.pkl", "rb"))
panels = [("Input", C["geoms"])] + [(k, res["world", 1, k]) for k in ("scaling only (B)", "fields differ, 0.25", "fields differ, 1")]
fig, axs = plt.subplots(2, 2, figsize=(19, 11.5))
for ax, (title, G) in zip(axs.ravel(), panels, strict=True):
    M.draw(ax, G, ["#9ecae1"] * len(G), lw=0.25); ax.autoscale_view(); ax.set_title(title)
plt.tight_layout(); plt.savefig("shares_world.png", dpi=90)
