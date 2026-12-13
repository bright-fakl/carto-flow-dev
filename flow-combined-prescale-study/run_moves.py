"""Where southern Africa's regions end up, and what carried them. Run with the main branch on PYTHONPATH."""
import sys, pickle
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import gsphere
from carto_flow.data import load_world
from carto_flow.flow_cartogram.sphere import to_plane

df = load_world()
names = list(df["name"].values)
W = ("Madagascar", "Mozambique", "South Africa")


def centroid(g):  # longitude and latitude of the largest polygon
    p = max(shapely.get_parts(shapely.make_valid(g)), key=lambda p: p.area).centroid
    return p.x, p.y


for key in ():
    before, after = pickle.load(open(f"sphere_{key}.pkl", "rb"))
    for n in W:
        a, b = centroid(before[names.index(n)]), centroid(after[names.index(n)])
        print(f"{key:14s} {n:12s} moved {111 * (b[0] - a[0]) * np.cos(np.radians(a[1])):6.0f} km east {111 * (b[1] - a[1]):6.0f} km north")

cart, inp, info = gsphere.morph(list(to_plane(df).geometry.values), df["pop_est"].values.astype(float), source="log", by_polygon=True,
                                shape_keeping=True, watch=[names.index(n) for n in W], grid=1024, n_iter=2000)
print("iterations", cart.last.iteration, "| group of each:", [int(info["group_of"][np.flatnonzero(info["unit_region"] == names.index(n))[0]]) for n in W])
for n in W:
    print(n, "carried by (km east, km north):", {k: tuple(int(x) for x in np.round(v / 1000)) for k, v in info["moved"][names.index(n)].items()})
