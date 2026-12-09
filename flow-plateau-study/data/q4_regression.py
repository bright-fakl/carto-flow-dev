"""Q4: effect of a lower step floor on runs with practical tolerances and the default stall rule (n_iter 1500)."""
import json
import shapely
import sys

sys.path.insert(0, "/home/fakl/carto-flow-dev/flow-plateau-study/data")
from harness import *

ctls = {
    "base": Base,
    "floor1e-3": make(Floor, floor=1e-3),
    "floor1e-4": make(Floor, floor=1e-4),
    "floor1e-5": make(Floor, floor=1e-5),
    "grow1e-5": make(Grow, floor=1e-5, grow=1.15, low=0.1),
}
tols = {"default 5%/10%": (0.05, 0.10), "1%/2%": (0.01, 0.02), "0.1%/1%": (0.001, 0.01), "0.01%/0.1%": (1e-4, 1e-3), "1e-4%/1e-4%": (1e-6, 1e-6)}
rows = []
for ds in sys.argv[1:]:
    gdf = load(ds)
    run(gdf, 3)
    for tname, (mt, xt) in tols.items():
        ref = None
        for cname, ctl in ctls.items():
            alg.StepController = ctl
            opts = MorphOptions(n_iter=1500, mean_tol=mt, max_tol=xt, show_progress=False, grid=256)
            t = time.perf_counter()
            res = create_flow_cartogram(gdf, "value", options=opts)
            sec = time.perf_counter() - t
            geom = res.to_geodataframe(include_errors=False, include_density=False).geometry
            tgt = gdf["value"].to_numpy() / gdf["value"].sum() * geom.area.sum()
            err = np.abs(geom.area.to_numpy() / tgt - 1)
            c = Base.log
            same = None
            if ref is None:
                ref = geom
            else:
                same = bool(np.allclose(shapely.get_coordinates(geom.values), shapely.get_coordinates(ref.values), atol=1e-6, rtol=0)) if len(c.errs) else None
            row = dict(dataset=ds, tol=tname, ctl=cname, status=str(res.status), iterations=len(c.errs), best_iteration=res.best_iteration, seconds=sec,
                       max_pct=float(err.max() * 100), mean_pct=float(err.mean() * 100), min_frac=float(min(c.fracs)), identical_to_base=same)
            rows.append(row)
            print(row, flush=True)
json.dump(rows, open("/home/fakl/carto-flow-dev/flow-plateau-study/data/q4_regression_" + "_".join(sys.argv[1:]) + ".json", "w"))
