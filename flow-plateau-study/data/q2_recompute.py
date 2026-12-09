"""Q2: districts, floor 1e-5: does the two-district floor depend on the recompute interval or the rasterizer? (1500 iterations)"""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

gdf = load("districts")
run(gdf, 3)
rows = []
for kw in [dict(recompute_every=10), dict(recompute_every=8), dict(recompute_every=6), dict(recompute_every=5), dict(recompute_every=3),
           dict(recompute_every=10, density_rasterization="center")]:
    r, res = run(gdf, 1500, ctl=make(Floor, floor=1e-5), **kw)
    n = len(Base.log.errs)
    E = np.abs(np.array(Base.log.errs, dtype=float))
    row = dict(options=kw, iterations=n, seconds=r["seconds"], max_pct=r["max_pct"], frac_end=Base.log.fracs[-1], top2=[int(i) for i in np.argsort(-E[-1])[:2]])
    rows.append(row)
    print(row, flush=True)
json.dump(rows, open("/home/fakl/carto-flow-dev/flow-plateau-study/data/q2_recompute.json", "w"))
