"""Screen candidate controllers: simulate the returned (best-by-L1) iterate at several iteration caps from one run."""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

name = sys.argv[1]
n = int(sys.argv[2])
which = sys.argv[3:]
gdf = load(name)
run(gdf, 3)
CAPS = [c for c in (80, 160, 320, 640, 1280, 2560, 5120, 10240) if c <= n]
CONFIGS = {
    "base": dict(ctl=Base),
    "dt0.05": dict(ctl=Base, dt=0.05),
    "noadapt": dict(ctl=Base, adaptive=False),
    "floor1/64": dict(ctl=make(Floor, floor=1 / 64)),
    "floor1/512": dict(ctl=make(Floor, floor=1 / 512)),
    "floor1e-4": dict(ctl=make(Floor, floor=1e-4)),
    "floor1/128": dict(ctl=make(Floor, floor=1/128)),
    "floor1e-3": dict(ctl=make(Floor, floor=1e-3)),
    "floor1e-5": dict(ctl=make(Floor, floor=1e-5)),
    "floor1e-6": dict(ctl=make(Floor, floor=1e-6)),
    "floor1/1024": dict(ctl=make(Floor, floor=1/1024)),
    "floor2e-3": dict(ctl=make(Floor, floor=2e-3)),
    "floor5e-4": dict(ctl=make(Floor, floor=5e-4)),
    "prop30": dict(ctl=make(Prop, k=30.0, lo=1e-4)),
    "prop100": dict(ctl=make(Prop, k=100.0, lo=1e-4)),
    "prop300": dict(ctl=make(Prop, k=300.0, lo=1e-4)),
    "prop100min": dict(ctl=make(Prop, k=100.0, lo=1e-4, combine=True)),
    "gf5_1.05": dict(ctl=make(Grow, floor=1e-5, grow=1.05, low=0.1)),
    "gf5_1.15": dict(ctl=make(Grow, floor=1e-5, grow=1.15, low=0.1)),
    "gf5_1.3": dict(ctl=make(Grow, floor=1e-5, grow=1.3, low=0.1)),
    "gf5_1.15l.03": dict(ctl=make(Grow, floor=1e-5, grow=1.15, low=0.03)),
    "gf5_1.1l.3": dict(ctl=make(Grow, floor=1e-5, grow=1.1, low=0.3)),
    "gf5_1.3l.3": dict(ctl=make(Grow, floor=1e-5, grow=1.3, low=0.3)),
    "grow": dict(ctl=make(Grow, floor=1e-3, grow=1.15, low=0.1)),
    "grow1.05": dict(ctl=make(Grow, floor=1e-3, grow=1.05, low=0.1)),
    "phys1": dict(ctl=make(Phys, s=1.0)),
    "phys0.3": dict(ctl=make(Phys, s=0.3)),
    "phys0.1": dict(ctl=make(Phys, s=0.1)),
    "phys0.03": dict(ctl=make(Phys, s=0.03)),
    "phys0.01": dict(ctl=make(Phys, s=0.01)),
    "phys1dt0.4": dict(ctl=make(Phys, s=1.0), dt=0.4),
    "phys0.3shr": dict(ctl=make(Phys, s=0.3, shrink=True)),
    "phys0.1shr": dict(ctl=make(Phys, s=0.1, shrink=True)),
    "phys0.03shr": dict(ctl=make(Phys, s=0.03, shrink=True)),
}
res_all = {}
for key in which:
    cfg = dict(CONFIGS[key])
    r, _ = run(gdf, n, **cfg)
    E = np.array(Base.log.errs, dtype=float)
    A = np.abs(E)
    l1 = A.sum(1)
    row = {}
    for cap in [c for c in CAPS if c <= len(E)] + ([len(E)] if len(E) < n else []):
        b = int(np.argmin(l1[:cap]))
        row[cap] = dict(best_max_pct=float(100 * (2 ** A[b].max() - 1)), last_max_pct=float(100 * (2 ** A[cap - 1].max() - 1)),
                        best_it=b + 1)
    share = np.array(Base.log.shares)
    fr = np.array(Base.log.fracs)
    res_all[key] = dict(seconds=r["seconds"], per_cap=row, final=r, frac_end=float(fr[-1]), share_end=float(share[-200:].mean()))
    print(key, f"time {r['seconds']:.1f}s", " ".join(f"{c}:{row[c]['best_max_pct']:.2e}/{row[c]['last_max_pct']:.1e}" for c in row),
          f"frac_end {fr[-1]:.4g} share {share[-200:].mean():.2f}", flush=True)
    json.dump(res_all[key], open(f"/home/fakl/carto-flow-dev/flow-plateau-study/data/screen_{name}_{key.replace('/', '_')}.json", "w"))
