"""One Voronoi run; prints a line starting with RESULT and a JSON dict.

Usage: run_one.py INPUT MODE PREMORPH WEIGHTED GROUPING [SEED]
INPUT: us_states, illinois, europe, africa, asia, south_america, north_america,
       ma_counties, us_districts, us_counties
MODE: posthoc (run, then result.repair_topology) | online (fix_topology=TopologyRepair every=5,
      contiguity stage only)
GROUPING: natural (state / division / state name) | kmeansK (K clusters of centroids, SEED)
"""

import hashlib
import json
import os
import sys
import time
import warnings

import numpy as np

warnings.simplefilter("ignore")
from carto_flow.data import load_us_census, load_world
from carto_flow.voronoi_cartogram import TopologyRepair, VoronoiOptions, create_voronoi_cartogram
import carto_flow.voronoi_cartogram.contiguity as vc

name, mode, premorph, weighted, grouping = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
seed = int(sys.argv[6]) if len(sys.argv) > 6 else 0

CONT = ("europe", "africa", "asia", "south_america", "north_america")


def load(name):
    if name == "us_states":
        return load_us_census(level="state"), "Division", "Population"
    if name in CONT:
        w = load_world()
        return w[w.continent == name.replace("_", " ").title()].copy(), None, "pop_est"
    if name == "illinois":
        g = load_us_census(level="congressional_district")
        return g[g["State Name"] == "Illinois"].copy(), None, "Population"
    if name == "ma_counties":
        g = load_us_census(level="county")
        return g[g["State Name"] == "Massachusetts"].copy(), None, "Population"
    if name == "us_districts":
        return load_us_census(level="congressional_district"), "State Name", "Population"
    if name == "us_counties":
        return load_us_census(level="county"), "State Name", "Population"
    raise SystemExit(name)


gdf, nat, wcol = load(name)
gdf = gdf.reset_index(drop=True)
if grouping == "natural":
    if nat is None:
        raise SystemExit("no natural grouping")
    group_by = nat
else:
    from scipy.cluster.vq import kmeans2

    k = int(grouping.replace("kmeans", ""))
    xy = np.array([[p.x, p.y] for p in gdf.geometry.centroid])
    xyn = (xy - xy.mean(0)) / xy.std()
    _, lab = kmeans2(xyn, k, minit="++", seed=seed)
    gdf["_grp"] = lab
    group_by = "_grp"
n_groups = int(gdf[group_by].nunique())

def area_err(cells):
    if not weighted:
        return None, None
    a = np.array([c.area for c in cells]); a = a / a.sum()
    w = gdf[wcol].to_numpy(float); w = w / w.sum()
    e = np.abs(a - w) / w * 100
    return float(e.mean()), float(e.max())


calls = []
orig = vc._repair_contiguity


def wrapped(cells, groups, **kw):
    if os.environ.get("CAPTURE") and kw.get("max_passes", 20) > 0:
        import pickle
        import shapely
        with open(os.environ["CAPTURE"], "ab") as fh:
            pickle.dump(([shapely.to_wkb(c) for c in cells], list(groups), kw), fh)
    t = time.perf_counter()
    out = orig(cells, groups, **kw)
    dt = time.perf_counter() - t
    if kw.get("max_passes", 20) > 0:
        calls.append({"t": dt, "left": len(out[1])})
    return out


vc._repair_contiguity = wrapped

kw = {"group_by": group_by}
if weighted:
    kw["weights"] = wcol
if premorph:
    kw["premorph"] = True
t0 = time.perf_counter()
extra = {}
if mode == "online":
    opts = VoronoiOptions(
        fix_topology=TopologyRepair(every=5, group_contiguity=True, adjacency=False, orientation=False)
    )
    final = create_voronoi_cartogram(gdf, options=opts, **kw)
    total = time.perf_counter() - t0
else:
    res = create_voronoi_cartogram(gdf, **kw)
    t_run = time.perf_counter() - t0
    before = res.analyze_topology(group_by)
    calls.clear()
    t1 = time.perf_counter()
    rep = res.repair_topology(group_by)
    t_rep = time.perf_counter() - t1
    total = time.perf_counter() - t0
    final = rep.cartogram
    m0 = res.metrics
    b_mean, b_max = area_err(list(res.cells))
    extra = {
        "own_mean_area_err_before": b_mean,
        "own_max_area_err_before": b_max,
        "t_run": t_run,
        "t_repair_topology": t_rep,
        "n_sat_before": len(before.discontiguous_groups),
        "n_groups_before": len({g for g, _ in before.discontiguous_groups}),
        "mean_area_err_before": m0.get("mean_area_error_pct"),
        "max_area_err_before": m0.get("max_area_error_pct"),
    }
after = final.analyze_topology(group_by)
m = final.metrics
own_mean, own_max = area_err(list(final.cells))
h = hashlib.md5()
for c in final.cells:
    h.update(c.wkb)
out = {
    "input": name,
    "mode": mode,
    "premorph": premorph,
    "weighted": weighted,
    "grouping": grouping,
    "seed": seed,
    "n": len(gdf),
    "n_groups": n_groups,
    "t_total": total,
    "repair_calls": len(calls),
    "t_repair_contig": sum(c["t"] for c in calls),
    "contig_left_first": calls[0]["left"] if calls else None,
    "contig_left_last": calls[-1]["left"] if calls else None,
    "n_sat_after": len(after.discontiguous_groups),
    "n_groups_after": len({g for g, _ in after.discontiguous_groups}),
    "mean_area_err": m.get("mean_area_error_pct"),
    "max_area_err": m.get("max_area_error_pct"),
    "own_mean_area_err": own_mean,
    "own_max_area_err": own_max,
    "cells_md5": h.hexdigest(),
    **extra,
}
print("RESULT " + json.dumps(out, default=float))
