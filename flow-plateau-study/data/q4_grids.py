"""Q4: lower floors on other grids (states, tolerances 1e-6, 2000 iterations, stall rule off)."""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

gdf = load("states")
run(gdf, 3)
rows = []
for grid in (128, 256, 512):
    for name, ctl in [("base", Base), ("floor1e-4", make(Floor, floor=1e-4)), ("floor1e-5", make(Floor, floor=1e-5))]:
        r, res = run(gdf, 2000, ctl=ctl, grid=grid)
        row = dict(grid=grid, ctl=name, iterations=len(Base.log.errs), seconds=r["seconds"], max_pct=r["max_pct"], min_frac=float(min(Base.log.fracs)))
        rows.append(row)
        print(row, flush=True)
json.dump(rows, open("/home/fakl/carto-flow-dev/flow-plateau-study/data/q4_grids.json", "w"))
