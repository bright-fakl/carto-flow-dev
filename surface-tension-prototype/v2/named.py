"""One row per named case: flow cartogram, v1 anchored, v2 at stickiness 1, zoomed, without adjacency lines."""

import matplotlib.pyplot as plt
import shapely

import figures as F

CASES = [
    ("eq-s-america", ("BRA",), "Brazil (equal area)", 0.75),
    ("eq-asia", ("CHI", "INI"), "China and India (equal area)", 0.65),
    ("eq-europe", ("DNK", "DEU"), "Denmark-Germany (equal area)", 0.75),
    ("pop-europe", ("Denm", "Germ"), "Denmark-Germany (population)", 0.75),
    ("eq-europe", ("FRA", "ITA"), "France-Italy (equal area)", 0.7),
    ("eq-africa", ("MOR", "ALG"), "Morocco-Algeria (equal area)", 0.9),
    ("pop-us", ("NC", "TN", "VA"), "North Carolina (population)", 0.9),
]
VARIANTS = [("flow", "flow cartogram"), ("v1", "first version, anchored"), ("k1", "second version, stickiness 1")]

fig, axs = plt.subplots(len(CASES), 3, figsize=(13, 4.3 * len(CASES)))
for row, (case, names, title, pad) in zip(axs, CASES):
    flow = F.E.geoms_of(case, "flow")
    lab = F.E.CASES[case]["labels"]
    idx = [lab.index(n) for n in names]
    # one window per row, from the flow cartogram
    b = shapely.union_all([max(shapely.get_parts(flow[i]), key=lambda p: p.area) for i in idx]).bounds
    w = max(b[2] - b[0], b[3] - b[1]) * pad
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    for ax, (vn, vt) in zip(row, VARIANTS):
        g, _ = F.load(case, vn)
        F.draw(ax, case, g, flow, "", fs=8, marks=False)
        ax.set_xlim(cx - w, cx + w)
        ax.set_ylim(cy - w, cy + w)
        ax.axis("on")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(f"{title}\n{vt}", fontsize=10)
plt.tight_layout()
plt.savefig(F.HERE / "named_cases.png", dpi=90)
