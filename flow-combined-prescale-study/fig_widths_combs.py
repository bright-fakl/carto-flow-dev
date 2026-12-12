"""The combs after the combined loop with Gaussian drop-offs of several widths."""
import sys, pickle, glob
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, synthetic as Sy
res = pickle.load(open(glob.glob("widths_syn2*.pkl")[0], "rb"))
fig, axs = plt.subplots(2, 4, figsize=(19, 9.5))
for i, (suffix, row) in enumerate((("", "Full scaling"), (", turned down", "Turned down"))):
    for ax, (w, s) in zip(axs[i], ((1, 0.18), (3, 0.54), (6, 1.08), (12, 2.16)), strict=True):
        M.draw(ax, res["syn2", f"width x{w}{suffix}"][:2], ["#9ecae1", "#fdae6b"], lw=0.4)
        ax.set_xlim(-4, 14); ax.set_ylim(-4, 12); ax.set_title(f"{row}, Gaussian width {s}")
plt.tight_layout(); plt.savefig("widths_combs.png", dpi=90, bbox_inches="tight")
