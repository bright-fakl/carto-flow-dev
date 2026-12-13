"""Run time of the flat flow, the weighted Mercator flow (test 61) and sphere mode on the same world data.

A flat grid of n cells includes a margin of half the map on each side, so it has about the resolution on land of a sphere
grid of n/2 cells around the equator. Times include producing the Equal Earth polygons. Best of two runs.
"""
import sys, time, warnings
sys.path.insert(0, "../flow-prescale-study"); sys.path.insert(0, ".")
import numpy as np, shapely
import geopandas as gpd
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
import run_conformal as rc

warnings.simplefilter("ignore")
values = rc.values


def sphere(size, **options):
    frame = gpd.GeoDataFrame({"v": values}, geometry=list(rc.lonlat), crs=4326)
    cart = create_flow_cartogram(frame, "v", options=MorphOptions(domain="sphere", grid=size, show_progress=False, **options))
    out = cart.to_geodataframe().geometry.to_crs(4326)
    shapely.transform(np.asarray(out.values, dtype=object), rc.equal_earth)
    e = cart.get_errors()
    return cart.niterations, e.mean_error_pct, e.max_error_pct, str(cart.status).split(".")[-1].lower()


def flat(size, weighted, **options):
    out, info = rc.flow(rc.merc if weighted else rc.equal, values, size, weighted, **options)
    if weighted:
        shapely.transform(shapely.transform(out, rc.mercator_inverse), rc.equal_earth)
    return int(info["it"]), info["mean"], info["max"], info["status"].split(".")[-1].lower()


def flat_default(size):
    frame = gpd.GeoDataFrame({"v": values}, geometry=list(rc.equal))
    cart = create_flow_cartogram(frame, "v", options=MorphOptions(grid=size, show_progress=False))
    e = cart.get_errors()
    return cart.niterations, e.mean_error_pct, e.max_error_pct, str(cart.status).split(".")[-1].lower()


RUNS = [("flat today", 512, lambda **o: flat(512, False, **o)), ("flat today", 1024, lambda **o: flat(1024, False, **o)),
        ("flat Mercator weighted", 512, lambda **o: flat(512, True, **o)),
        ("flat Mercator weighted", 1024, lambda **o: flat(1024, True, **o)),
        ("sphere", 256, lambda **o: sphere(256, n_iter=3000, stall_patience=None, **o)),
        ("sphere", 512, lambda **o: sphere(512, n_iter=3000, stall_patience=None, **o)),
        ("sphere, default stop", 256, lambda **o: sphere(256, **o)), ("flat, default stop", 512, lambda **o: flat_default(512))]
sphere(64, n_iter=20), flat(128, False, n_iter=20), flat(128, True, n_iter=20)  # compile
for name, size, run in RUNS:
    best = np.inf
    for _ in range(2):
        start = time.perf_counter()
        it, mean, worst, status = run()
        best = min(best, time.perf_counter() - start)
    print(f"{name:24s} grid {size:5d}: {status:10s} {it:5d} it, {best:6.2f} s, {1000 * best / it:6.2f} ms/it, mean {mean:.2f}% max {worst:.1f}%", flush=True)
