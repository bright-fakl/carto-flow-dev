"""World map on the 1024-cell grid: with and without the field. Selected countries are colored."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
C = next(iter(b.load("world")))
load = lambda f: pickle.load(open(f, "rb"))[0]
COLORS = {"Antarctica": "#d95f0e", "Greenland": "#31a354", "Russia": "#756bb1", "Canada": "#e34a9b", "Japan": "#de2d26", "Taiwan": "#000000"}
fc = [COLORS.get(n, "#9ecae1") for n in C["names"]]
panels = [("Input", C["geoms"]),
          ("Full morph + full scaling (no field): converged, 127 iterations", load("grid_base_full_1024.pkl")),
          ("Scaling + morph within groups (no field): converged, 261", load("grid_base_share0_1024.pkl")),
          ("Field, difference capped at 1, threshold 2: converged, 235", load("cap_world_1024_1_2_200.pkl")),
          ("Field, difference capped at 1, threshold 0.5: converged, 519", load("cap_world_1024_1_0.5_200.pkl")),
          ("Morph alone: not converged after 2000", load("grid_base_morph_1024.pkl"))]
fig, axs = plt.subplots(3, 2, figsize=(19, 16.5))
for ax, (title, G) in zip(axs.ravel(), panels, strict=True):
    M.draw(ax, G, fc, lw=0.25); ax.autoscale_view(); ax.set_title(title)
plt.tight_layout(); plt.savefig("grid_world.png", dpi=90)
