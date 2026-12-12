import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
import synthetic as Sy
res = pickle.load(open("trace.pkl", "rb"))
g0 = Sy.cases()[2][1]
rows = [((0.01, False), "no push, distance 0.12"), ((0.002, False), "no push, distance 0.02"), ((0.04, False), "no push, distance 0.47"), ((0.01, True), "with push, distance 0.12")]
steps = [None, 4, 9, 19, 29]
fig, axs = plt.subplots(len(rows), len(steps), figsize=(18, 13))
for r, (key, lab) in enumerate(rows):
    for c, s in enumerate(steps):
        ax = axs[r, c]
        M.draw(ax, (g0 if s is None else res[key][s])[:2], ["#9ecae1", "#fdae6b"], lw=0.4)
        ax.set_xlim(-6, 16); ax.set_ylim(-6, 14)
        ax.set_title((f"{lab}\ninput" if s is None else f"after step {s + 1} of 30"), fontsize=11)
plt.tight_layout(); plt.savefig("trace.png", dpi=85, bbox_inches="tight")
