import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
import synthetic as Sy
R = pickle.load(open("bench_rigid_all.pkl", "rb")); B = pickle.load(open("bench_blend_all.pkl", "rb"))
T = pickle.load(open("combs.pkl", "rb"))
g0 = Sy.cases()[2][1]
rows = [
    ("Test case used before (gaps 0.1 and 0.3)",
     [("input", g0), ("rigid + check: after pre-scaling", R["syn2", "+reach"]["pre"]),
      ("rigid + check: after the morph", R["syn2", "+reach"]["end"]), ("blended + push: after pre-scaling", B["syn2", "cut 30, 30 steps"]["pre"])]),
    ("Tighter: every gap 0.02 (point spacing 0.03)",
     [("input", T[0.02, "input"]), ("current solver: no solution", None),
      ("with fix: after pre-scaling", T[0.02, "fixed"][0]), ("with fix: after the morph", T[0.02, "fixed"][1])]),
]
fig, axs = plt.subplots(2, 4, figsize=(17, 8))
for r, (title, panels) in enumerate(rows):
    lim = shapely.total_bounds(np.array([x for _, gs in panels[:3] if gs is not None for x in gs[:2]], dtype=object))
    for c, (lab, gs) in enumerate(panels):
        ax = axs[r, c]
        if gs is None:
            ax.text(0.5, 0.5, "RuntimeError:\nconstraints are infeasible", ha="center", va="center", transform=ax.transAxes, fontsize=12, color="#b00020")
            ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
        else:
            M.draw(ax, gs[:2], ["#9ecae1", "#fdae6b"], lw=0.4)
        ax.set_xlim(lim[0] - 1.5, lim[2] + 1.5); ax.set_ylim(lim[1] - 1.5, lim[3] + 1.5)
        ax.set_title(f"{title}\n{lab}" if c == 0 else lab, fontsize=11)
plt.tight_layout(); plt.savefig("combs.png", dpi=100, bbox_inches="tight")
