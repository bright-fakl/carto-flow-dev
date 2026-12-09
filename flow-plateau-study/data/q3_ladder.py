"""Q3: max error of the returned cartogram against the iteration cap and time, per controller (tolerances 1e-6, stall rule off)."""
import json
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

ds = sys.argv[1]
CAPS = [160, 320, 640, 1280, 2560]
CONFIGS = {
    "default": dict(ctl=Base),
    "dt=0.05": dict(ctl=Base, dt=0.05),
    "adaptive_dt=False": dict(ctl=Base, adaptive=False),
    "(a) floor 1/64": dict(ctl=make(Floor, floor=1 / 64)),
    "(a) floor 1e-4": dict(ctl=make(Floor, floor=1e-4)),
    "(a) floor 1e-5": dict(ctl=make(Floor, floor=1e-5)),
    "(b) step ~ 30 x error": dict(ctl=make(Prop, k=30.0, lo=1e-4)),
    "(b') physical step, s=0.1": dict(ctl=make(Phys, s=0.1)),
    "(c) grow back 1.15, floor 1e-5": dict(ctl=make(Grow, floor=1e-5, grow=1.15, low=0.1)),
}
gdf = load(ds)
run(gdf, 3)
out = {}
for name, cfg in CONFIGS.items():
    out[name] = []
    for cap in CAPS:
        r, _ = run(gdf, cap, **dict(cfg))
        r["cap"] = cap
        r["iterations_run"] = len(Base.log.errs)
        out[name].append(r)
        print(ds, name, cap, f"{r['seconds']:.2f}s", f"max {r['max_pct']:.2e}%", "ran", r["iterations_run"], flush=True)
        if r["iterations_run"] < cap:  # converged: larger caps give the same run
            break
json.dump(out, open(f"/home/fakl/carto-flow-dev/flow-plateau-study/data/q3_ladder_{ds}.json", "w"), indent=1)
