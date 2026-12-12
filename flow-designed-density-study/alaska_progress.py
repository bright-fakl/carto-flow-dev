import sys, warnings, numpy as np, shapely
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
warnings.filterwarnings("ignore")
import run_study as r
from designed_density import DesignedDensity
from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.algorithm import morph_geometries
C = r.M.load_case("us")
k = C["names"].index("Alaska")
idx = max(range(len(C["geoms"][k].geoms)), key=lambda i: C["geoms"][k].geoms[i].area)
a0 = C["geoms"][k].geoms[idx].area
steps = (0, 20, 50, 80, 120, 200)
fig, ax = plt.subplots(2, len(steps), figsize=(18, 6.5))
for row, (name, kw) in enumerate((("alone", None), ("in the US map", None))):
    geoms, values = C["geoms"], C["values"]
    if row == 0:  # Alaska and one high-density region far away, so only the held shape matters
        j = C["names"].index("New York")
        geoms, values = [geoms[k], geoms[j]], np.array([values[k], values[j]])
    target = C["values"].sum() / sum(g.area for g in C["geoms"])
    for c, n in enumerate(steps):
        g = geoms
        if n:
            g = list(morph_geometries(geoms, values, target_density=target if row else None,
                     options=MorphOptions(show_progress=False, density_mod=DesignedDensity(), n_iter=n)).get_geometry())
        p = g[0 if row == 0 else k].geoms[idx]
        ax[row, c].fill(*p.exterior.xy, color="#8fb0dd"); ax[row, c].plot(*p.exterior.xy, "k", lw=.4)
        ax[row, c].set_aspect("equal"); ax[row, c].set_xticks([]); ax[row, c].set_yticks([])
        ax[row, c].set_title(f"{name}, {n} iterations\narea {p.area / a0:.0%}, elongation {r.M.elongation(shapely.make_valid(p)):.1f}", fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=100)
