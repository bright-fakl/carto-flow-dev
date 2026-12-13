"""Two close squares and the combs: blended scaling fields against least-squares translations."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
old, new = pickle.load(open("ls_small.pkl", "rb")), pickle.load(open("ls_small3.pkl", "rb"))
cases = (("syn3", "close squares"), ("syn2", "combs, gap 0.1"), ("comb0.02", "combs, gap 0.02"))
cols = (("Input", old, "input"), ("Blend, full", old, "blend full"), ("Blend, within", old, "blend within"),
        ("Least squares, full", new, "ls full"), ("Least squares, within", new, "ls within"), ("Least squares, free scaling", new, "ls within, free scaling"))
fig, axs = plt.subplots(len(cases), len(cols), figsize=(24, 12))
for row, (case, label) in zip(axs, cases, strict=True):
    for ax, (title, res, key) in zip(row, cols, strict=True):
        G = res[case, key]
        for g, color in zip(G, ["#3182bd", "#fdae6b", "#bdbdbd", "#bdbdbd"], strict=True):
            M.draw(ax, [g], [color], lw=0.5)
        ax.autoscale_view(); ax.set_title(f"{label}: {title}", fontsize=10)
plt.tight_layout(); plt.savefig("ls_small.png", dpi=80)
