import os, sys
sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import load, MorphOptions, create_flow_cartogram
import carto_flow.flow_cartogram.stepsize as ss
import numpy as np, time

def go(gdf, floor, alpha, tol=1e-6, n=2560, stall=None, **kw):
    ss.FLOOR = floor
    if alpha is None: os.environ.pop("CF_ALPHA", None)
    else: os.environ["CF_ALPHA"] = str(alpha)
    t = time.perf_counter()
    r = create_flow_cartogram(gdf, "value", options=MorphOptions(n_iter=n, mean_tol=tol[0] if isinstance(tol,tuple) else tol, max_tol=tol[1] if isinstance(tol,tuple) else tol, stall_patience=stall, show_progress=False, **kw))
    sec = time.perf_counter() - t
    return f"{r.status.value:10s} it={r.niterations:5d} max={r.best.errors.max_error_pct:.3g}% {sec:.1f}s"

for name in ("states", "districts"):
    g = load(name)
    go(g, 0.125, None, n=3)
    for label, floor, alpha, kw in [
        ("default", 0.125, None, {}), ("floor1e-5", 1e-5, None, {}),
        ("cap0.5", 0.125, 0.5, {}), ("cap1", 0.125, 1.0, {}), ("cap2", 0.125, 2.0, {}),
        ("cap1 noadapt", 0.125, 1.0, {"adaptive_dt": False}),
        ("cap1 R=1", 0.125, 1.0, {"recompute_every": 1}),
    ]:
        print(name, f"{label:14s}", go(g, floor, alpha, **kw), flush=True)
