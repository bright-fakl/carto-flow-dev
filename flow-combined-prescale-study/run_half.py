"""Flat runs with polygon groups and riding along. Arguments: case (world, namerica, us) strength (0: the library)."""
import sys, pickle, math
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import bench as b, gstep, make_figures as M
from carto_flow.data import load_world
from carto_flow.geo_utils import densify_coverage

case, strength = sys.argv[1], float(sys.argv[2])
gstep.METHOD = "cut"
if case == "namerica":
    df = densify_coverage(load_world().query("continent == 'North America'").to_crs("EPSG:9311"), 50_000)
    geoms, values, names = list(df.geometry.values), df["pop_est"].values.astype(float), list(df["name"].values)
else:
    C = next(iter(b.load(case)))
    geoms, values, names = list(C["geoms"]), C["values"], list(C["names"])
width = 0.773 * 0.02 * math.sqrt(shapely.area(geoms).sum())
cart, info = gstep.morph(geoms, values, [[i] for i in range(len(geoms))], source="log" if strength else "off", by_polygon=bool(strength),
                         follow=10.6 * width if strength else None, strength=strength, grid=1024, n_iter=2000)
out = list(cart.get_geometry())
big = lambda g: max(shapely.get_parts(shapely.make_valid(g)), key=lambda p: p.area)
watch = {"world": ["Canada", "United States of America", "Brazil", "Argentina", "Australia", "Greenland"],
         "namerica": ["Canada", "United States of America", "Mexico", "Greenland", "Cuba"],
         "us": ["Alaska", "Texas", "California", "Florida", "Michigan", "Hawaii"]}[case]
shape = {n[:8]: round(float(M.iou_similarity(M.normalize(big(geoms[names.index(n)])), M.normalize(big(out[names.index(n)])))), 2) for n in watch}
print(f"{case:8s} strength {strength:g}: {str(cart.status).split('.')[-1]} it {cart.last.iteration} max {cart.get_errors().max_error_pct:.3g} "
      f"invalid {sum(not x.is_valid for x in out)} overlap {100 * M.overlap(out)[0]:.2g}% {info['seconds']:.0f} s {shape}", flush=True)
pickle.dump((geoms, out, names), open(f"half_{case}_{strength:g}.pkl", "wb"))
