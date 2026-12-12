import sys, time
sys.path.insert(0, "../flow-prescale-study")
import make_figures as M
from prescale_flow import flow_prescale
from carto_flow.flow_cartogram import MorphOptions, morph_geometries

C = M.load_case("us")
g, v, comps = C["geoms"], C["values"], C["comps"]
td = v.sum() / sum(x.area for x in g)
opts = MorphOptions(show_progress=False)
morph_geometries(g, v, target_density=td, options=opts)  # warm up numba
probes = M.make_probes(C)[0]
for label, pts in (("no extra points", None), ("2000 extra points", probes)):
    for _ in range(3):
        t0 = time.perf_counter()
        r = flow_prescale(g, v, comps, points=pts)
        t1 = time.perf_counter()
        morph_geometries(r.geometries, v, target_density=td, options=opts)
        t2 = time.perf_counter()
        print(f"{label}: pre {t1-t0:.2f} s, morph {t2-t1:.2f} s")
t0 = time.perf_counter(); morph_geometries(g, v, target_density=td, options=opts)
print(f"no pre-scaling morph {time.perf_counter()-t0:.2f} s")
import shapely
print(len(g), "states", int(sum(shapely.get_num_coordinates(x) for x in g)), "vertices", "groups", [len(c) for c in comps])
