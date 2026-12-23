"""Run time by phase of sphere flow cartograms of the bundled world data.

Usage: python profile_run.py OUT.json
"""

import json
import sys
import time
import warnings
from collections import defaultdict

import carto_flow.data as data
from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import _sphere, algorithm, component_flow, sphere_component_flow, sphere_rings

warnings.filterwarnings("ignore")
times = defaultdict(float)
calls = defaultdict(int)


def timed(owner, name, key):
    original = getattr(owner, name)

    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            calls[key] += 1
            return original(*args, **kwargs)
        finally:
            times[key] += time.perf_counter() - start

    setattr(owner, name, wrapper)


timed(sphere_rings.SphereRings, "density", "rasterization")
timed(sphere_rings.SphereRings, "_closed", "closing rings (inside rasterization and polygon cells)")
timed(sphere_rings.SphereRings, "displace", "vertex moving")
timed(sphere_rings.SphereRings, "compute_areas", "areas (all callers)")
timed(sphere_rings.SphereRings, "geometries", "output polygons")
timed(_sphere.SphereVelocityComputer, "compute", "Poisson solve and gradient")
timed(sphere_component_flow.SphereComponentFlow, "velocity", "component scaling: field")
timed(component_flow.ComponentFlow, "solver_input", "component scaling: solver input")
timed(sphere_component_flow, "_fit_rotations", "  component: rotation fit")
timed(sphere_component_flow, "sphere_distances", "  component: distances to coasts")
timed(sphere_rings.SphereRings, "polygon_cells", "  component: polygon cells")
timed(algorithm, "compute_error_metrics", "error evaluation")

world = data.load_world()
run = lambda **kw: create_flow_cartogram(world, "pop_est", options=MorphOptions(show_progress=False, **kw), projection="sphere")
for scaling in (None, "flow"):
    run(grid=64, n_iter=30, component_scaling=scaling)  # compile

results = []
for scaling in (None, "flow"):
    for grid in (128, 256, 512, 1024):
        times.clear()
        calls.clear()
        start = time.perf_counter()
        out = run(grid=grid, component_scaling=scaling)
        total = time.perf_counter() - start
        record = {
            "scaling": scaling,
            "grid": grid,
            "total": total,
            "iterations": out.niterations,
            "status": str(out.status),
            "mean_error_pct": out.get_errors().mean_error_pct,
            "max_error_pct": out.get_errors().max_error_pct,
            "times": dict(times),
            "calls": dict(calls),
        }
        print(json.dumps(record), flush=True)
        results.append(record)
json.dump(results, open(sys.argv[1], "w"), indent=1)
