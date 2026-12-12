import sys, pickle
sys.path.insert(0, "../flow-prescale-study")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
import synthetic as Sy
R = pickle.load(open("bench_rigid_all.pkl", "rb")); B = pickle.load(open("bench_blend_all.pkl", "rb"))
C = M.load_case("world"); col = M.group_colors(C); names = C["names"]
V = [(R, "+reach", "Rigid groups + contact check"), (B, "cut 30, 30 steps", "Blended + push")]
get = lambda case, D, key, kind: D[case, key][kind]
fig = plt.figure(figsize=(14, 24))
gs = fig.add_gridspec(5, 1, height_ratios=[1, 1.5, 1, 1.9, 1.3])
ref = get("world", R, "+reach", "pre")
b = shapely.total_bounds(np.array([ref[names.index(n)] for n in ("Japan", "Taiwan", "South Korea")], dtype=object))
d = 0.2 * max(b[2] - b[0], b[3] - b[1])
for r, (title, kind) in enumerate([("World: after pre-scaling", "pre"), ("East Asia: after pre-scaling", "pre"), ("World: after the morph", "end")]):
    sub = gs[r].subgridspec(1, 2)
    for c, (D, key, lab) in enumerate(V):
        ax = fig.add_subplot(sub[c]); M.draw(ax, get("world", D, key, kind), col)
        bb = shapely.total_bounds(np.array(get("world", R, "+reach", kind), dtype=object))
        if r == 1: ax.set_xlim(b[0] - d, b[2] + d); ax.set_ylim(b[1] - d, b[3] + d)
        else: ax.set_xlim(bb[0], bb[2]); ax.set_ylim(bb[1], bb[3])
        ax.set_title(f"{title}\n{lab}" if c == 0 else lab, fontsize=11)
shapes = {n: (rr, p) for n, rr, p in C["shapes"]}
ns = ["Japan", "Taiwan", "Greenland", "Canada", "Australia"]
sub = gs[3].subgridspec(len(ns), 3, wspace=0.05, hspace=0.05)
for i, n in enumerate(ns):
    for j, (D, key, lab) in enumerate([(None, None, "Input shape")] + V):
        ax = fig.add_subplot(sub[i, j])
        g = M.shape_of(C["geoms"] if D is None else get("world", D, key, "pre"), *shapes[n])
        g = shapely.union_all([x for x in shapely.get_parts(g) if x.geom_type in ("Polygon", "MultiPolygon")])
        M.draw(ax, [M.normalize(g)], ["#c9d6e8"]); ax.autoscale_view(); ax.axis("off")
        if i == 0: ax.set_title(lab, fontsize=11)
        if j == 0: ax.text(-0.05, 0.5, n, transform=ax.transAxes, ha="right", fontsize=11)
title, sg, v = Sy.cases()[2]
sub = gs[4].subgridspec(1, 3)
for j, (D, key, lab) in enumerate([(None, None, "Interlocking combs: input")] + V):
    ax = fig.add_subplot(sub[j])
    gg = sg if D is None else get("syn2", D, key, "pre")
    M.draw(ax, gg[:2], ["#9ecae1", "#fdae6b"])
    bb = shapely.total_bounds(np.array(gg[:2], dtype=object)); ax.set_xlim(bb[0] - 1, bb[2] + 1); ax.set_ylim(bb[1] - 1, bb[3] + 1)
    ax.set_title(lab if D is None else f"{lab}: after pre-scaling", fontsize=11)
plt.savefig("final.png", dpi=90, bbox_inches="tight")
