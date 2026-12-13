"""The component flow inside the library's loop, with the three solver inputs, against the library as it is."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Taiwan": "#000000", "Greenland": "#31a354", "Antarctica": "#d95f0e"}
W, U = next(iter(b.load("world"))), next(iter(b.load("us")))
panels = [("Input", U["geoms"], W["geoms"])]
for key, title in (("off", "Library as it is"), ("full", "Scaling added, input unchanged"), ("ratio", "Scaling added, group share removed (ratio)"), ("log", "Scaling added, group share removed (log)")):
    u, w = f"gstep_us_{key}.pkl", f"gstep_world_{key}.pkl"
    panels.append((title, pickle.load(open(u, "rb"))[0] if os.path.exists(u) else [], pickle.load(open(w, "rb"))[0] if os.path.exists(w) else []))
fig, axs = plt.subplots(len(panels), 2, figsize=(19, 4.8 * len(panels)), gridspec_kw={"width_ratios": [1, 1.6]})
for (title, u, w), (left, right) in zip(panels, axs, strict=True):
    if len(u):
        M.draw(left, u, ["#9ecae1"] * len(u), lw=0.3)
    if len(w):
        M.draw(right, w, [COLORS.get(n, "#9ecae1") for n in W["names"]], lw=0.25)
    for ax in (left, right):
        ax.autoscale_view(); ax.set_title(title, fontsize=11)
plt.tight_layout(); plt.savefig("gstep.png", dpi=75)
