"""Experiment 1b: does the antimeridian stay glued?

Probe points are placed on the two copies of the antimeridian in the plane (lon = -180 and lon = +180 at the same
latitudes, every 2 deg from 80 S to 80 N); on the sphere each pair is one point. They are displaced by the planar
flow (``displacement_coords``), inverse-projected, and the great-circle distance between the two images is reported.
A distance > 0 means the map tears or overlaps along the antimeridian when it is put back on the sphere.

Run from the repository root: PYTHONPATH=src NUMBA_NUM_THREADS=2 python study_sphere/exp1b_seam.py
"""

import json
import sys
import warnings

import numpy as np
import pyproj

sys.path.insert(0, "study_sphere")
from common import PROJECTIONS, SPHERE_LL, gc_distance_km, load_world, sph_area_any

from carto_flow.flow_cartogram import MorphOptions, create_flow_cartogram

warnings.filterwarnings("ignore")
lats = np.arange(-80, 80.1, 2.0)
res = {}
for column in ["pop_est", "synthetic"]:
    world = load_world(drop_antarctic=column == "pop_est")
    if column == "synthetic":
        rng = np.random.default_rng(0)
        world["synthetic"] = [sph_area_any(g) for g in world.geometry] * 2.0 ** rng.uniform(-1, 1, len(world))
    for name in ["lambert_cea", "mollweide", "eckert4"]:
        proj = PROJECTIONS[name][0]
        fwd = pyproj.Transformer.from_crs(SPHERE_LL, proj, always_xy=True)
        inv = pyproj.Transformer.from_crs(proj, SPHERE_LL, always_xy=True)
        xw, yw = fwd.transform(np.full_like(lats, -179.999999), lats)
        xe, ye = fwd.transform(np.full_like(lats, 179.999999), lats)
        probes = np.column_stack([np.r_[xw, xe], np.r_[yw, ye]])
        gp = world.to_crs(proj)
        c = create_flow_cartogram(
            gp, column, displacement_coords=probes, options=MorphOptions(grid=512, show_progress=False), validate=False
        )
        q = np.asarray(c.get_coords())
        lon, lat = inv.transform(q[:, 0], q[:, 1])
        n = len(lats)
        d = gc_distance_km(lon[:n], lat[:n], lon[n:], lat[n:])
        f = np.isfinite(d)
        # how far did the probes move at all (km on the sphere), for scale
        moved = gc_distance_km(np.r_[np.full(n, -180.0), np.full(n, 180.0)], np.r_[lats, lats], lon, lat)
        res[f"{column}/{name}"] = {
            "pairs": n,
            "no_inverse": int((~f).sum()),
            "median_gap_km": round(float(np.median(d[f])), 1) if f.any() else None,
            "max_gap_km": round(float(np.max(d[f])), 1) if f.any() else None,
            "west_side_no_inverse": int((~np.isfinite(lon[:n])).sum()),
            "east_side_no_inverse": int((~np.isfinite(lon[n:])).sum()),
            "median_probe_move_km": round(float(np.nanmedian(moved)), 1),
        }
        print(column, name, res[f"{column}/{name}"], flush=True)
json.dump(res, open("study_sphere/exp1b_results.json", "w"), indent=1)
