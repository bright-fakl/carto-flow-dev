"""Voronoi premorph and tile pre-morph with grid 256 and "auto"."""
import time, warnings
import numpy as np, shapely
import carto_flow.data as data
import carto_flow.flow_cartogram as flow
from carto_flow.voronoi_cartogram import create_voronoi_cartogram
from run import census, metrics

warnings.simplefilter("ignore")
for level in ["state", "congressional_district", "county"]:
    g = census(level)
    for col in ["Population", "Black or African American"]:
        for name, grid in [("256", 256), ("auto", "auto")]:
            o = flow.MorphOptions(grid=grid, n_iter=400, show_progress=False)
            t = time.perf_counter()
            m = flow.create_flow_cartogram(g, col, options=o, validate=False)
            tm = time.perf_counter() - t
            r = metrics(np.asarray(shapely.make_valid(m.best.geometry)), np.asarray(g[col], float))
            line = f"{level} {col[:5]} {name}: premorph {m.status.value} off20={r['off20']} mean={r['mean']:.1f} t={tm:.1f}s"
            if level != "county" and col == "Population":
                t = time.perf_counter()
                v = create_voronoi_cartogram(g, weights=col, premorph=o)
                e = np.abs(v.area_errors)
                line += f" | voronoi mean={e.mean():.2f} max={e.max():.1f} t={time.perf_counter()-t:.1f}s"
            print(line, flush=True)
# tile pre-morph: states sized by House seats, n_iter=100 as in the library default
g = census("state")
seats = np.maximum(np.round(g.Population / g.Population.sum() * 435), 1)
g = g.assign(count=seats)
for name, grid in [("256", 256), ("auto", "auto")]:
    t = time.perf_counter()
    m = flow.create_flow_cartogram(g, "count", options=flow.MorphOptions(grid=grid, n_iter=100, show_progress=False), validate=False)
    r = metrics(np.asarray(shapely.make_valid(m.best.geometry)), np.asarray(seats, float))
    print(f"tiles premorph {name}: {m.status.value} mean={r['mean']:.2f} max={r['max']:.1f} t={time.perf_counter()-t:.2f}s")
