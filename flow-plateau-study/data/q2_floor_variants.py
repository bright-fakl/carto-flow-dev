"""Q2: does the floor of the districts (two regions at +1e-5 log2) depend on the grid, the recompute interval, the rasterizer?"""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *
from carto_flow.data import load_us_census

d = load_us_census(level="congressional_district", population=True, contiguous_only=True, simplify=1000).reset_index(drop=True)
gdf = load("districts")
print([(i, d.iloc[i].get("State Name", ""), d.iloc[i].get("DISTRICT", "")) for i in (88, 294)])
run(gdf, 3)
rows = {}
for key, kw in {
    "grid256": {},
    "grid512": dict(grid=512),
    "grid128": dict(grid=128),
    "recompute1": dict(recompute_every=1, recompute_on_rise=None),
    "center": dict(density_rasterization="center"),
}.items():
    n = 1500 if key != "grid512" else 2500
    r, res = run(gdf, n, ctl=make(Floor, floor=1e-5), **kw)
    E = np.abs(np.array(Base.log.errs, dtype=float))
    b = int(np.argmin(E.sum(1)))
    top = np.argsort(-E[b])[:4]
    rows[key] = dict(n_run=len(E), seconds=r["seconds"], best_max_log2=float(E[b].max()), best_max_pct=r["max_pct"], top=top.tolist(),
                     top_err=[float(E[b][i]) for i in top], median=float(np.median(E[b])), p99=float(np.percentile(E[b], 99)))
    print(key, rows[key], flush=True)
json.dump(rows, open("/home/fakl/carto-flow-dev/flow-plateau-study/data/q2_floor_variants.json", "w"))
