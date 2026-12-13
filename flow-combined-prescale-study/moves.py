"""Displacement of southern Africa's regions and their neighbors in the sphere results, and shape scores."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely, pyproj, make_figures as M
from carto_flow.data import load_world
from carto_flow.flow_cartogram.sphere import RADIUS as R

src = open("run_sphere.py").read()
exec(src[src.index("def local(g)"):src.index("shape = {}")])
names = list(load_world()["name"].values)


def centroid(g):
    p = max(shapely.get_parts(shapely.make_valid(g)), key=lambda p: p.area).centroid
    return np.array([p.x, p.y])


for key in ("off", "log_poly_keep", "log_poly_keep_follow1000", "log_poly_keep_follow2000"):
    b, a = pickle.load(open(f"sphere_{key}.pkl", "rb"))
    moved = {}
    for n in ("South Africa", "Mozambique", "Madagascar", "Brazil", "Australia"):
        p, q = centroid(b[names.index(n)]), centroid(a[names.index(n)])
        moved[n] = (round(111 * (q[0] - p[0]) * np.cos(np.radians(p[1]))), round(111 * (q[1] - p[1])))
    shape = {n[:6]: round(float(M.iou_similarity(M.normalize(local(b[names.index(n)])), M.normalize(local(a[names.index(n)])))), 2)
             for n in ("South Africa", "Argentina", "Madagascar", "Greenland", "Japan", "Australia", "Canada")}
    print(key, "moved", moved, "\n     shapes", shape)
