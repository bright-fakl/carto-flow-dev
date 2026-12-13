"""World on the sphere (Equal Earth): input, the library's sphere morph and the component flow."""
import sys, pickle, os
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np, shapely, pyproj
import make_figures as M
from carto_flow.data import load_world

COLORS = {"Canada": "#e34a9b", "Russia": "#756bb1", "United States of America": "#fdd49e", "China": "#fdae6b", "Japan": "#de2d26",
          "Taiwan": "#000000", "Greenland": "#31a354", "Antarctica": "#d95f0e"}
names = list(load_world()["name"].values)
t = pyproj.Transformer.from_crs("EPSG:4326", "ESRI:54035", always_xy=True)


def project(geoms):
    out = []
    for g in geoms:
        g = shapely.segmentize(shapely.make_valid(g), 1.0)
        out.append(shapely.transform(g, lambda c: np.column_stack(t.transform(c[:, 0], np.clip(c[:, 1], -90, 90)))))
    return out


runs = {k: pickle.load(open(f"sphere_{k}.pkl", "rb")) for k in ("off", "log_poly", "log_poly_keep") if os.path.exists(f"sphere_{k}.pkl")}
panels = [("Input", runs["log_poly"][0])] + [({"off": "Library sphere morph as it is", "full": "Grouped by country, input unchanged", "log": "Grouped by country, log", "full_poly": "Grouped by polygon, input unchanged", "log_poly": "Grouped by polygon, log", "log_poly_keep": "Grouped by polygon, log, shape-keeping field"}[k], v[1]) for k, v in runs.items()]
fig, axs = plt.subplots(2, 2, figsize=(20, 10.4))
for ax, (title, g) in zip(axs.ravel(), panels):
    M.draw(ax, project(g), [COLORS.get(n, "#9ecae1") for n in names], lw=0.25)
    ax.autoscale_view(); ax.set_title(title, fontsize=12)
plt.tight_layout(); plt.savefig("sphere_keep.png", dpi=80)
