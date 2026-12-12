import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, synthetic as Sy
res = pickle.load(open("comb_final.pkl", "rb")); res["world", "push"] = pickle.load(open("comb_push.pkl", "rb"))["world", "combined 0.02 push"]
V = [("plain", "Morph only"), ("two-stage", "Pre-scale (rigid), then morph"), ("combined 0.02", "Combined, one loop")]
W = M.load_case("world"); VW = V + [("push", "Combined + group push")]; U = M.load_case("us")
fig = plt.figure(figsize=(21, 22))
gs = fig.add_gridspec(4, 1, height_ratios=[1, 1.15, 2.1, 1.5], hspace=0.12)
for r, (C, key, title) in enumerate([(W, "world", "World"), (U, "us", "US states")]):
    col = M.group_colors(C); sub = gs[r].subgridspec(1, len(VW if key == 'world' else V))
    for c, (v, lab) in enumerate(VW if key == 'world' else V):
        ax = fig.add_subplot(sub[c]); M.draw(ax, res[key, v], col); ax.autoscale_view()
        bb = shapely.total_bounds(np.array(res[key, "two-stage"], dtype=object))
        ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3]); ax.set_title(f"{title}: {lab}" if c == 0 else lab, fontsize=11)
items = [(W, "world", n) for n in ("Antarctica", "Greenland", "Australia", "Russia", "Japan", "Taiwan")] + [(U, "us", "Alaska")]
sub = gs[2].subgridspec(len(items), 5, wspace=0.05, hspace=0.05)
for i, (C, key, n) in enumerate(items):
    shp = {a: (b_, p) for a, b_, p in C["shapes"]}
    for j, (v, lab) in enumerate([(None, "Input shape")] + VW):
        if v == "push" and key == "us": continue
        ax = fig.add_subplot(sub[i, j])
        g = M.shape_of(C["geoms"] if v is None else res[key, v], *shp[n])
        g = shapely.union_all([x for x in shapely.get_parts(g) if x.geom_type in ("Polygon", "MultiPolygon")])
        M.draw(ax, [M.normalize(g)], ["#c9d6e8"]); ax.autoscale_view(); ax.axis("off")
        if i == 0: ax.set_title(lab, fontsize=11)
        if j == 0: ax.text(-0.05, 0.5, n, transform=ax.transAxes, ha="right", fontsize=11)
sg = Sy.cases()[2][1]
sub = gs[3].subgridspec(1, 4)
for j, (v, lab) in enumerate([(None, "Interlocking combs: input")] + V):
    ax = fig.add_subplot(sub[j]); gg = sg if v is None else res["syn2", v]
    M.draw(ax, gg[:2], ["#9ecae1", "#fdae6b"]); ax.set_xlim(-4, 14); ax.set_ylim(-4, 12); ax.set_title(lab, fontsize=11)
plt.savefig("combined2.png", dpi=85, bbox_inches="tight")
