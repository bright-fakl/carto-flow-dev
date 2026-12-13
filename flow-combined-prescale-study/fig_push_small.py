"""Synthetic cases: A and B with and without the push apart."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import bench as b, make_figures as M
res = pickle.load(open("push_small.pkl", "rb"))
cases = list(b.load("syn0,syn1,syn2,syn3"))
cols = (("Input", None), ("A", ("A", False)), ("A with push", ("A", True)), ("B", ("B", False)), ("B with push", ("B", True)))
fig, axs = plt.subplots(len(cases), len(cols), figsize=(20, 15))
for row, C in zip(axs, cases, strict=True):
    for ax, (title, key) in zip(row, cols, strict=True):
        G = C["geoms"] if key is None else res[(C["case"], *key)]
        M.draw(ax, G, ["#9ecae1"] * len(G), lw=0.4); ax.autoscale_view(); ax.set_title(f"{C['case']}: {title}")
plt.tight_layout(); plt.savefig("push_small.png", dpi=80)
