"""Combs and US states: morph field alone, and with the scaling fields, both in the same unit."""
import sys, pickle, glob
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, bench as b
res = pickle.load(open(glob.glob("matched_syn2*.pkl")[0], "rb"))
us = next(iter(b.load("us")))
cols = (("morph only", "Morph field alone"), ("average x1", "+ scaling, Gaussian width x1"),
        ("average x6", "+ scaling, width x6"), ("average x12", "+ scaling, width x12"))
fig, axs = plt.subplots(2, 5, figsize=(24, 9))
M.draw(axs[0, 0], next(iter(b.load("syn2")))["geoms"][:2], ["#9ecae1", "#fdae6b"], lw=0.4)
M.draw(axs[1, 0], us["geoms"], ["#9ecae1"] * len(us["geoms"]), lw=0.4)
axs[0, 0].set_title("Input"); axs[1, 0].set_title("Input")
for j, (key, title) in enumerate(cols, start=1):
    M.draw(axs[0, j], res["syn2", key][:2], ["#9ecae1", "#fdae6b"], lw=0.4)
    M.draw(axs[1, j], res["us", key], ["#9ecae1"] * len(us["geoms"]), lw=0.4)
    axs[0, j].set_title(title); axs[1, j].set_title(title)
for ax in axs.ravel():
    ax.autoscale_view(); ax.set_aspect("equal")
plt.tight_layout(); plt.savefig("matched.png", dpi=90, bbox_inches="tight")
