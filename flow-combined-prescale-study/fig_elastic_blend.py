"""Squares and combs: blended scaling alone against the stiff solve that wants the blend's strain."""
import pickle, sys
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
res = {}
for c in ("syn3", "syn2", "comb0.02"):
    res.update(pickle.load(open(f"elastic_blend_{c}.pkl", "rb")))
rows = [(c, l, w) for c, l in (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02")) for w in (1, 4, 8)]
cols = ("input", "blend alone", "stiff solve", "stiff solve, rotation kept")
fig, axs = plt.subplots(len(rows), len(cols), figsize=(19, 34))
for row, (case, label, w) in zip(axs, rows, strict=True):
    for ax, key in zip(row, cols, strict=True):
        G = res[case, "input"] if key == "input" else res[case, key, w]
        for g, color in zip(G[:2], ["#3182bd", "#fdae6b"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}, width x{w}: {key}", fontsize=10)
plt.tight_layout(); plt.savefig("elastic_blend.png", dpi=70)
