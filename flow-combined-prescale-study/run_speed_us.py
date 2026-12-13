"""Run time of flat and sphere mode for one country (contiguous US states, population). Best of two runs.

Cells across the country: about half the flat grid (the margin) and about 0.16 of the sphere grid (58 of 360 degrees).
"""
import time, warnings
import numpy as np
from carto_flow.data import load_us_census
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.simplefilter("ignore")
us = load_us_census(population=True, contiguous_only=True, simplify=1000)
column = next(c for c in us.columns if "pop" in c.lower())
print(len(us), "states,", us.crs.name, column)


def run(domain, size):
    frame = us if domain == "plane" else us.to_crs(4326)
    options = MorphOptions(domain=domain, grid=size, show_progress=False, n_iter=3000, stall_patience=None)
    cart = create_flow_cartogram(frame, column, options=options)
    cart.to_geodataframe().to_crs(us.crs)
    e = cart.get_errors()
    return cart.niterations, e.mean_error_pct, e.max_error_pct, str(cart.status).split(".")[-1].lower()


run("plane", 64), run("sphere", 64)  # compile
for domain, size in (("plane", 256), ("plane", 512), ("sphere", 256), ("sphere", 512), ("sphere", 1024), ("sphere", 2048)):
    best = np.inf
    for _ in range(2):
        start = time.perf_counter()
        it, mean, worst, status = run(domain, size)
        best = min(best, time.perf_counter() - start)
    print(f"{domain:7s} grid {size:5d}: {status:10s} {it:5d} it, {best:6.2f} s, {1000 * best / it:6.2f} ms/it, mean {mean:.2f}% max {worst:.1f}%", flush=True)
