import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, synthetic as Sy, glob
res = pickle.load(open("comb_final.pkl", "rb"))
g = pickle.load(open(glob.glob("gated_*.pkl")[0], "rb"))
res.update(g)
V = [("plain", "Morph only"), ("two-stage", "Pre-scale (rigid), then morph"), ("combined 0.02", "Combined, full scaling"),
     ("combined 0.02 tau 0.25", "Combined, turned down (0.25)"), ("combined 0.02 tau 0.5", "Combined, turned down (0.5)")]
W = M.load_case("world"); col = M.group_colors(W)
fig = plt.figure(figsize=(22, 20))
gs = fig.add_gridspec(3, 1, height_ratios=[1, 2.2, 1], hspace=0.12)
sub = gs[0].subgridspec(1, 5)
bb = shapely.total_bounds(np.array(res["world", "two-stage"], dtype=object))
for c, (v, lab) in enumerate(V):
    ax = fig.add_subplot(sub[c]); M.draw(ax, res["world", v], col); ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_title(lab, fontsize=12)
ns = ["Antarctica", "Greenland", "Australia", "Russia", "Japan", "Taiwan"]
shp = {a: (b_, p) for a, b_, p in W["shapes"]}
sub = gs[1].subgridspec(len(ns), 6, wspace=0.05, hspace=0.05)
for i, n in enumerate(ns):
    for j, (v, lab) in enumerate([(None, "Input shape")] + V):
        ax = fig.add_subplot(sub[i, j])
        s = M.shape_of(W["geoms"] if v is None else res["world", v], *shp[n])
        s = shapely.union_all([x for x in shapely.get_parts(s) if x.geom_type in ("Polygon", "MultiPolygon")])
        M.draw(ax, [M.normalize(s)], ["#c9d6e8"]); ax.autoscale_view(); ax.axis("off")
        if i == 0: ax.set_title(lab, fontsize=12)
        if j == 0: ax.text(-0.05, 0.5, n, transform=ax.transAxes, ha="right", fontsize=12)
sg = Sy.cases()[2][1]
sub = gs[2].subgridspec(1, 5)
for j, (v, lab) in enumerate(V):
    ax = fig.add_subplot(sub[j]); M.draw(ax, res["syn2", v][:2], ["#9ecae1", "#fdae6b"]); ax.set_xlim(-4, 14); ax.set_ylim(-4, 12); ax.set_title("Combs: " + lab, fontsize=11)
plt.savefig("gated.png", dpi=80, bbox_inches="tight")
