"""Q2: trace the two stuck California districts at floor 1e-5, recompute_every 10."""
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

gdf = load("districts")
run(gdf, 3)
for kw in (dict(), dict(recompute_on_rise=None), dict(recompute_every=5)):
    r, res = run(gdf, 1500, ctl=make(Floor, floor=1e-5), **kw)
    E = np.array(Base.log.errs, dtype=float)
    print(kw, "n_run", len(E), "frac", Base.log.fracs[-1])
    if len(E) >= 1500:
        for i in (88, 294):
            print(i, "iterations 600..1500 step 100:", [f"{E[t, i]:+.2e}" for t in range(600, 1500, 100)])
            print(i, "consecutive 1000..1012:", [f"{E[t, i]:+.2e}" for t in range(1000, 1012)])
        print("fracs", [f"{Base.log.fracs[t]:.1e}" for t in range(100, 1500, 150)])
        print("shares", [f"{Base.log.shares[t]:.2f}" for t in range(100, 1500, 150)])
