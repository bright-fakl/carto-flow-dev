"""Squares and combs: the stiffness-weighted solve with and without a penalty on rotation, 256 cells."""
import pickle, glob, sys
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
res = {}
for f in glob.glob("elastic_256_direct_*.pkl"):
    res.update(pickle.load(open(f, "rb")))
rows = (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02"))
cols = ("input", "constant stiffness", "soft water 0.0001", "soft water, no rotation", "soft water, no rotation, boxed-in")
fig, axs = plt.subplots(3, len(cols), figsize=(22, 13))
for row, (case, label) in zip(axs, rows, strict=True):
    for ax, key in zip(row, cols, strict=True):
        for g, color in zip(res[case, key][:2], ["#3182bd", "#fdae6b"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}: {key}", fontsize=10)
plt.tight_layout(); plt.savefig("elastic_rot.png", dpi=80)
