import sys, pickle
sys.path.insert(0, "../flow-prescale-study")
import numpy as np, shapely, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M
res = pickle.load(open("res.pkl", "rb")); res.update(pickle.load(open("res_push.pkl", "rb")))
C = M.load_case("world"); col = M.group_colors(C)
V = [("rigid + check", "Rigid groups + contact check"), ("blend l=0.02", "Blended, no push (0.02)"), ("push l=0.01", "Blended + push (0.01)"), ("push l=0.02", "Blended + push (0.02)")]
names = C["names"]
def box_of(sel, geoms, pad=0.15):
    b = shapely.total_bounds(np.array([geoms[names.index(n)] for n in sel], dtype=object))
    d = pad * max(b[2] - b[0], b[3] - b[1])
    return b[0] - d, b[2] + d, b[1] - d, b[3] + d
rows = [("World: after pre-scaling", "pre"), ("East Asia: after pre-scaling", "asia"), ("World: after the morph", "end")]
shape_names = ["Japan", "Taiwan", "Greenland", "Russia"]
fig = plt.figure(figsize=(20, 17))
gs_ = fig.add_gridspec(4, 1, height_ratios=[1, 1.5, 1, 1.5])
top = {0: gs_[0].subgridspec(1, 4), 1: gs_[1].subgridspec(1, 4), 2: gs_[2].subgridspec(1, 4)}
for r, (title, kind) in enumerate(rows):
    for c, (key, lab) in enumerate(V):
        ax = fig.add_subplot(top[r][c])
        geoms = res["world", key]["end" if kind == "end" else "pre"]
        M.draw(ax, geoms, col)
        if kind == "asia":
            x0, x1, y0, y1 = box_of(["Japan", "Taiwan", "South Korea"], res["world", "rigid + check"]["pre"], 0.2)
        else:
            b = shapely.total_bounds(np.array(res["world", "rigid + check"]["end" if kind == "end" else "pre"], dtype=object))
            x0, x1, y0, y1 = b[0], b[2], b[1], b[3]
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1)
        ax.set_title(f"{title}\n{lab}" if c == 0 else lab, fontsize=11)
sub = gs_[3].subgridspec(len(shape_names), 5, wspace=0.05, hspace=0.05)
shapes = {n: (r_, p) for n, r_, p in C["shapes"]}
cols = [("input", "Input shape")] + V
for i, n in enumerate(shape_names):
    for j, (key, lab) in enumerate(cols):
        ax = fig.add_subplot(sub[i, j])
        geoms = C["geoms"] if key == "input" else res["world", key]["pre"]
        g = M.shape_of(geoms, *shapes[n])
        g = shapely.union_all([x for x in shapely.get_parts(g) if x.geom_type in ("Polygon", "MultiPolygon")])
        M.draw(ax, [M.normalize(g)], ["#c9d6e8"])
        ax.autoscale_view(); ax.axis("off")
        if i == 0: ax.set_title(lab, fontsize=11)
        if j == 0: ax.text(-0.05, 0.5, n, transform=ax.transAxes, ha="right", fontsize=11)
plt.savefig("world_push.png", dpi=100, bbox_inches="tight")
