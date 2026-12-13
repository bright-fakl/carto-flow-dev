"""Squares and combs: stiffer land next to another group."""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
NAMES = ("even land", "stiff x100", "stiff x10, no change there", "stiff x100, no change there", "stiff x100, no change, wider")
res = {}
for c in ("syn3", "syn2", "comb0.02"):
    res.update(pickle.load(open(f"elastic_land_{c}.pkl", "rb")))
rows = (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02"))
cols = ("input", *NAMES)
fig, axs = plt.subplots(3, len(cols), figsize=(27, 13))
for row, (case, label) in zip(axs, rows, strict=True):
    for ax, key in zip(row, cols, strict=True):
        for g, color in zip(res[case, key][:2], ["#3182bd", "#fdae6b"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}: {key}", fontsize=10)
plt.tight_layout(); plt.savefig("elastic_land.png", dpi=70)
