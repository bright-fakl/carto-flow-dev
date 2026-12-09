import json, os, sys, time, warnings
import numpy as np
sys.path.insert(0, "/home/fakl/carto-flow-dev/adaptive-step-control")
warnings.filterwarnings("ignore")
import shapely
from carto_flow import data
from carto_flow.flow_cartogram import MorphOptions as _MO
from carto_flow.flow_cartogram.anisotropy import DirectionalTensor
INPUTS = {"states": data.load_us_census(population=True).reset_index(drop=True),
          "districts": data.load_us_census(population=True, level="congressional_district").reset_index(drop=True)}
BALANCED = _MO.preset_balanced()
ANISOTROPY = {"horizontal": DirectionalTensor(theta=0, Dpar=4, Dperp=0.3), "tangential": DirectionalTensor.tangential(Dpar=4, Dperp=0.3), "tilted": DirectionalTensor(theta=np.pi / 6, Dpar=4, Dperp=0.3)}
def true_errors(geometries, values):
    a = shapely.area(np.asarray(list(geometries), dtype=object)); w = np.asarray(values, float)
    return np.abs(a / (w / w.sum() * a.sum()) - 1.0)
from carto_flow.flow_cartogram import CartogramWorkflow, MorphOptions, create_flow_cartogram
import carto_flow.flow_cartogram.stepsize as ss

VARIANTS = {"current": (0.125, None), "floor1e-5": (1e-5, None), "cap1": (0.125, 1.0), "cap2": (0.125, 2.0)}
def use(v):
    floor, alpha = VARIANTS[v]
    ss.FLOOR = floor
    os.environ.pop("CF_ALPHA", None)
    if alpha: os.environ["CF_ALPHA"] = str(alpha)

def source(name): return INPUTS["states" if name in ANISOTROPY else name]
def opts(name, grid, dt=0.2, tol=None, **extra):
    kw = {"grid": grid, "dt": dt, "n_iter": 400, "show_progress": False}
    if name in ANISOTROPY:
        kw.update({k: getattr(BALANCED, k) for k in ("Dx", "Dy", "mean_tol", "max_tol")}, area_scale=1e-6, anisotropy=ANISOTROPY[name])
    if tol is not None: kw.update(mean_tol=tol[0], max_tol=tol[1])
    kw.update(extra)
    return MorphOptions(**kw)
def err(g, gdf): return round(float(true_errors(g, gdf["Population"]).max() * 100), 3)
def single(name, grid, dt=0.2, tol=None, **kw):
    gdf = source(name); r = create_flow_cartogram(gdf, "Population", options=opts(name, grid, dt, tol, **kw))
    return (r.niterations, r.status.value[:4], err(r.get_geometry(), gdf))
def multires(name, tol):
    gdf = source(name); wf = CartogramWorkflow(gdf, "Population", options=opts(name, 256, 0.2, tol, n_iter=300))
    wf.morph_multiresolution(min_resolution=128, levels=3)
    return (sum(r.niterations for r in wf.results[1:]), wf.last.status.value[:4], err(wf.last.get_geometry(), gdf))
def cont(name, grid, first, tol):
    gdf = source(name); wf = CartogramWorkflow(gdf, "Population", options=opts(name, grid, 0.2, first)); wf.morph()
    r = wf.morph(options=opts(name, grid, 0.2, tol)); return (r.niterations, r.status.value[:4], err(r.get_geometry(), gdf))
def late(name, grid, dt, rise):
    gdf = source(name)
    r = create_flow_cartogram(gdf, "Population", options=opts(name, grid, dt, (1e-6, 1e-6), n_iter=300, stall_patience=None, snapshot_every=1, recompute_on_rise=rise))
    t = np.array([true_errors(s.geometry, gdf["Population"]).max() * 100 for s in r.snapshots.snapshots])[-50:]
    return (round(float(np.median(t)), 4), round(float(t.max()), 4))

cases = []
A = ("horizontal", "tangential", "tilted")
for a in A:
    for dt in (0.4, 0.6, 0.8): cases.append((f"aniso {a} dt {dt}", single, (a, 256, dt)))
for g, dt in ((128, 0.4), (512, 0.4), (256, 0.2), (256, 0.4)): cases.append((f"states {g} default dt {dt}", single, ("states", g, dt)))
for dt in (0.2, 0.4): cases.append((f"districts 256 default dt {dt}", single, ("districts", 256, dt)))
cases.append(("districts 128 default", single, ("districts", 128)))
for g in (128, 256):
    for lab, tol in (("1/2", (0.01, 0.02)), (".1/.2", (0.001, 0.002))): cases.append((f"states {g} tol {lab}", single, ("states", g, 0.2, tol)))
for lab, args in (("states 256 .2/.4", ("states", 256, 0.2, (0.002, 0.004))), ("states 256 .2/.4 dt .4", ("states", 256, 0.4, (0.002, 0.004))),
                  ("states 256 .5/1", ("states", 256, 0.2, (0.005, 0.01))), ("states 512 .5/1", ("states", 512, 0.2, (0.005, 0.01))),
                  ("districts 256 .5/1", ("districts", 256, 0.2, (0.005, 0.01))), ("districts 128 .2/.4", ("districts", 128, 0.2, (0.002, 0.004)))):
    cases.append((lab, single, args))
cases.append(("states .2/.4 rise None", lambda: single("states", 256, 0.2, (0.002, 0.004), recompute_on_rise=None), ()))
for lab, args in (("multires states .5/1", ("states", (0.005, 0.01))), ("multires states .2/.4", ("states", (0.002, 0.004))),
                  ("multires districts default", ("districts", None)), ("multires districts .5/1", ("districts", (0.005, 0.01))), ("multires districts .2/.4", ("districts", (0.002, 0.004)))):
    cases.append((lab, multires, args))
for name in ("states", "districts"):
    cases.append((f"cont {name} 5/20 -> .5/1", cont, (name, 256, (0.05, 0.2), (0.005, 0.01))))
    cases.append((f"cont {name} 1/2 -> .1/.2", cont, (name, 256, (0.01, 0.02), (0.001, 0.002))))
for dt in (0.2, 0.4):
    for rise in (0.01, None): cases.append((f"late states dt {dt} rise {rise}", late, ("states", 256, dt, rise)))
cases.append(("late districts dt .2", late, ("districts", 256, 0.2, 0.01)))

out = {}
for label, fn, args in cases:
    row = {}
    for v in VARIANTS:
        use(v)
        try: row[v] = fn(*args)
        except Exception as e: row[v] = ("ERR", type(e).__name__, str(e)[:60])
    out[label] = row
    print(f"{label:30s}", " | ".join(f"{v} {' '.join(map(str, r))}" for v, r in row.items()), flush=True)
    json.dump(out, open(os.path.join(os.path.dirname(__file__), "cases.json"), "w"), indent=1)
