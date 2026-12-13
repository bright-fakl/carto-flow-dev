"""Anisotropic velocity field: does it counter the north-south stretching of the world map?

The input is stretched north-south by ``s``, morphed, and squeezed back. That is the same as solving
d2phi/dx2 + s2 d2phi/dy2 and keeps every area target. World, 512 cells, no stall rule.
"layout" is the north-south over east-west spread of the land (input 0.54); "shapes" is the area-weighted median
change of the height/width ratio of the regions' largest polygons (1 = unchanged, above 1 = taller).
"""
import sys, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import geopandas as gpd
from carto_flow.flow_cartogram import MorphOptions, algorithm, create_flow_cartogram
import bench as b
from run_comb_lib import shapes
from run_circles import paint
from run_circles_limits import clusters, original
from run_gate import draw_outline, gated_field
from run_antarctica import stretch, with_record

warnings.simplefilter("ignore")
C = next(iter(b.load("world")))
geoms, values = list(C["geoms"]), np.asarray(C["values"], float)
groups = clusters(geoms, 0.04 * np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).sum()))
others = [i for i in range(len(geoms)) if C["names"][i] != "Antarctica"]


def scale_y(g, s):
    return list(shapely.transform(np.asarray(g, dtype=object), lambda xy: xy * (1.0, s)))


def shape_stretch(out):
    ratios, weights = [], []
    for i in others:
        boxes = []
        for g in (geoms[i], out[i]):
            x0, y0, x1, y1 = max(shapely.get_parts(g), key=shapely.area).bounds
            boxes.append((y1 - y0) / max(x1 - x0, 1e-9))
        ratios.append(boxes[1] / max(boxes[0], 1e-9))
        weights.append(shapely.area(out[i]))
    order = np.argsort(ratios)
    cum = np.cumsum(np.asarray(weights)[order])
    return np.asarray(ratios)[order][np.searchsorted(cum, cum[-1] / 2)]


FIELDS = [("today", lambda rec: original), ("rim only", lambda rec: gated_field(groups, set(), rec)),
          ("circles", lambda rec: with_record(groups, False, rec))]
SCALES = [1.0, 1.5, 2.0]
fig, axes = plt.subplots(2 * len(FIELDS), len(SCALES), figsize=(8 * len(SCALES), 8 * len(FIELDS)), constrained_layout=True)
for row, (name, field) in enumerate(FIELDS):
    for col, s in enumerate(SCALES):
        record = []
        scaled = scale_y(geoms, s)
        algorithm.compute_density_field_from_geometries = field(record)
        cart = create_flow_cartogram(gpd.GeoDataFrame({"v": values}, geometry=scaled), "v",
                                     options=MorphOptions(grid=512, n_iter=3000, stall_patience=None, show_progress=False))
        algorithm.compute_density_field_from_geometries = original
        out, e = scale_y(list(cart.get_geometry()), 1 / s), cart.get_errors()
        sh = shapes(C, list(shapely.make_valid(np.asarray(out, dtype=object))))
        status = str(cart.status).split(".")[-1].lower()
        text = ", ".join(f"{k} {sh.get(k)}" for k in ("Canada", "Greenland", "Japan", "Australia", "Alaska") if k in sh)
        head = f"{name}, s = {s}: {status}, max {e.max_error_pct:.0f}%\nlayout {stretch(out):.2f}, shapes {shape_stretch(out):.2f}"
        print(head.replace("\n", " "), f"mean {e.mean_error_pct:.3g}", text, flush=True)
        top, bottom = axes[2 * row, col], axes[2 * row + 1, col]
        draw_outline(top, scaled if record else geoms, record)
        if record:
            top.set_aspect(1 / s)
        top.set_title(f"{name}, s = {s}: outline at start" if record else "input", fontsize=11)
        paint(bottom, out, [plt.cm.tab20(i % 20) for i in range(len(out))])
        bottom.set_title(f"{head}\n{text}", fontsize=10)
fig.savefig("aniso.png", dpi=80)
