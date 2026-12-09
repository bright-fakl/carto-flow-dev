"""Untested cases of the step floor (issue 202): counties, quadtree windows, density modulators,
prescale_components, grid 1024. Usage: python q8_untested_cases.py <group> [variant ...]. Writes q8_<group>.json."""
import json, sys, time, warnings
from pathlib import Path

import numpy as np
import shapely

import carto_flow.flow_cartogram.stepsize as ss
from carto_flow import data
from carto_flow.flow_cartogram import CartogramWorkflow, MorphOptions, create_flow_cartogram
from carto_flow.flow_cartogram import algorithm as alg
from carto_flow.flow_cartogram.density import DensityBorderExtension, Smooth

warnings.filterwarnings("ignore")
VARIANTS = {"current": (0.125, 0.125), "floor1e-5": (1e-5, 0.125), "single": (1e-5, 1e-5)}
MIN = [1.0]

class Rec(ss.StepController):
    def update(self, e, score):
        super().update(e, score)
        MIN[0] = min(MIN[0], self.fraction)

alg.StepController = Rec

def load(level, **kw):
    g = data.load_us_census(population=True, level=level, **kw).reset_index(drop=True)
    return g

def err(geoms, v):
    a = shapely.area(np.asarray(list(geoms), dtype=object)); w = np.asarray(v, float)
    e = np.abs(a / (w / w.sum() * a.sum()) - 1) * 100
    return round(float(e.max()), 3), round(float(e.mean()), 4)

def single(g, **kw):
    kw.setdefault("n_iter", 1000)
    t = time.perf_counter()
    r = create_flow_cartogram(g, "Population", options=MorphOptions(show_progress=False, **kw))
    sec = time.perf_counter() - t
    mx, mean = err(r.get_geometry(), g["Population"])
    return dict(it=r.niterations, status=r.status.value, max=mx, mean=mean, sec=round(sec, 1), minfrac=float(f"{MIN[0]:.2e}"))

def multires(g, **kw):
    kw.setdefault("n_iter", 500)
    t = time.perf_counter()
    wf = CartogramWorkflow(g, "Population", options=MorphOptions(show_progress=False, **kw))
    wf.morph_multiresolution(min_resolution=128, levels=3)
    sec = time.perf_counter() - t
    mx, mean = err(wf.last.get_geometry(), g["Population"])
    return dict(it=sum(r.niterations for r in wf.results[1:]), status=wf.last.status.value, max=mx, mean=mean,
                levels=[(r.niterations, r.status.value[:4]) for r in wf.results[1:]], sec=round(sec, 1), minfrac=float(f"{MIN[0]:.2e}"))

TOLS = {"default": {}, "1/2": dict(mean_tol=0.01, max_tol=0.02), ".1/.2": dict(mean_tol=0.001, max_tol=0.002)}

def cases(group):
    if group == "counties":
        g = load("county", contiguous_only=True, simplify=1000)
        print("counties", len(g), "min pop", g["Population"].min(), flush=True)
        for tol in ("default", "1/2"):
            yield f"counties 256 {tol}", lambda tol=tol: single(g, grid=256, n_iter=500, **TOLS[tol])
            yield f"counties 512 {tol}", lambda tol=tol: single(g, grid=512, n_iter=500, **TOLS[tol])
            yield f"counties multires {tol}", lambda tol=tol: multires(g, grid=256, **TOLS[tol])
        return
    s = load("state", contiguous_only=True)
    d = load("congressional_district", contiguous_only=True, simplify=1000)
    if group == "quadtree":
        for nm, g in (("states", s), ("districts", d)):
            for tol in ("default", ".1/.2"):
                yield f"quadtree {nm} {tol}", lambda g=g, tol=tol: single(g, grid=256, validity="repair-quadtree", **TOLS[tol])
    elif group == "modulators":
        for mname, mod in (("border", DensityBorderExtension), ("smooth", Smooth)):
            for nm, g in (("states", s), ("districts", d)):
                for tol in ("default", ".1/.2"):
                    yield f"{mname} {nm} {tol}", lambda g=g, tol=tol, mod=mod: single(g, grid=256, density_mod=mod(), **TOLS[tol])
    elif group == "prescale":
        a = load("state", contiguous_only=False)
        for nm, g in (("states+AK+HI", a), ("states", s), ("districts", d)):
            for tol in ("default", ".1/.2"):
                yield f"prescale {nm} {tol}", lambda g=g, tol=tol: single(g, grid=256, prescale_components=True, **TOLS[tol])
    elif group == "grid1024":
        for nm, g in (("states", s), ("districts", d)):
            for tol in ("default", ".1/.2"):
                yield f"grid1024 {nm} {tol}", lambda g=g, tol=tol: single(g, grid=1024, **TOLS[tol])

if __name__ == "__main__":
    group = sys.argv[1]
    out_path = Path(__file__).with_name(f"q8_{group}.json")
    out = json.loads(out_path.read_text()) if out_path.exists() else {}
    for label, fn in cases(group):
        for v, (floor, restart) in VARIANTS.items():
            if v in out.get(label, {}):
                continue
            ss.FLOOR, ss.RESTART_FLOOR = floor, restart
            MIN[0] = 1.0
            try:
                row = fn()
            except Exception as e:
                row = dict(status="ERR", error=f"{type(e).__name__}: {e}"[:200])
            out.setdefault(label, {})[v] = row
            out_path.write_text(json.dumps(out, indent=1))
            print(f"{label:34s} {v:10s} {row}", flush=True)
