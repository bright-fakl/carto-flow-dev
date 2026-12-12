"""Alaska (US states map): input outline over the result of each variant."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
from shapely import affinity
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import make_figures as M, bench as b, gauss
C = next(iter(b.load("us")))
name, regions, part = next(s for s in C["shapes"] if s[0].startswith("Alask"))
res = pickle.load(open("matched_syn2_syn0_syn1_syn3_us.pkl", "rb"))
gauss.WIDTH = 1
combined, _ = gauss.combined_morph(list(C["geoms"]), C["values"], C["comps"], ell=0.02, every=3, n_iter=700)
shape = lambda G: M.shape_of(G, regions, part)
a = shape(C["geoms"])
def centered(g, scale=1.0):
    c = g.centroid
    return affinity.scale(affinity.translate(g, -c.x, -c.y), scale, scale, origin=(0, 0))
def draw(ax, g, **kw):
    for p in shapely.get_parts(g):
        if p.geom_type == "Polygon":
            ax.fill(*p.exterior.xy, **kw)
cols = (("Morph field alone", res["us", "morph only"]), ("Morph + scaling, matched units", res["us", "average x1"]),
        ("Combined loop of test 8/10", combined))
fig, axs = plt.subplots(2, 3, figsize=(19, 13))
for j, (title, G) in enumerate(cols):
    x = shape(G)
    x = shapely.union_all([p for p in shapely.get_parts(shapely.make_valid(x)) if p.geom_type in ("Polygon", "MultiPolygon")])
    iou = float(M.iou_similarity(M.normalize(a), M.normalize(x)))
    for i, scale in enumerate((1.0, np.sqrt(a.area / x.area))):
        ax = axs[i, j]
        draw(ax, centered(a), fc="none", ec="#d95f0e", lw=1.0)
        draw(ax, centered(x, scale), fc="#3182bd", ec="#08519c", lw=0.5, alpha=0.55)
        ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([]); ax.autoscale_view()
    axs[0, j].set_title(f"{title}\ntrue size: area is {x.area / a.area:.3f} of the input")
    axs[1, j].set_title(f"enlarged to the input's area: shape score {iou:.2f}")
plt.suptitle("Alaska: input (orange outline) and result (blue)")
plt.tight_layout(rect=(0, 0, 1, 0.97), h_pad=3); plt.savefig("alaska.png", dpi=90)
