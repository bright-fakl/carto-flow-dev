"""Synthetic cases and the US: scaling only against shares set by the neighbors."""
import pickle, glob, sys
sys.path.insert(0, "../flow-prescale-study")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, bench as b
res = pickle.load(open(glob.glob("shares_syn2*.pkl")[0], "rb"))
cases = [c for c in b.load("syn2,syn0,syn1,syn3")]
cols = ("scaling only (B)", "fields differ, 0.25", "fields differ, 1", "nearness, 0.25")
fig, axs = plt.subplots(len(cases), 5, figsize=(22, 4.2 * len(cases)))
for i, C in enumerate(cases):
    n = len(C["geoms"])
    colors = [["#9ecae1", "#fdae6b", "#a1d99b", "#bcbddc"][k % 4] for k, idx in enumerate(C["comps"]) for _ in idx]
    order = [j for idx in C["comps"] for j in idx]
    colors = [c for _, c in sorted(zip(order, colors, strict=True))]
    for ax, G, t in zip(axs[i], [C["geoms"]] + [res[C["case"], 1, k] for k in cols], ("input",) + cols, strict=True):
        M.draw(ax, G, colors, lw=0.4); ax.autoscale_view(); ax.set_title(f"{C['case']}: {t}")
plt.tight_layout(); plt.savefig("shares_synthetic.png", dpi=80)
