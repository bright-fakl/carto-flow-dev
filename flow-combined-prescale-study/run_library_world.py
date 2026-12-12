"""The library's flow morph (no prototype code) on the same world case, with several option sets."""
import sys, time
sys.path.insert(0, "../flow-prescale-study")
import numpy as np
import make_figures as M
from carto_flow.flow_cartogram import MorphOptions, morph_geometries
from run_comb_lib import shapes
C = M.load_case("world")
g, v = list(C["geoms"]), C["values"]
td = v.sum() / sum(x.area for x in g)
for label, kw in (("default", {}), ("n_iter=2000", dict(n_iter=2000)), ("grid=512, n_iter=2000", dict(grid=512, n_iter=2000)),
                  ("dt=0.1, n_iter=2000", dict(dt=0.1, n_iter=2000)), ("prescale_components", dict(prescale_components=True)),
                  ("high quality preset", None)):
    o = MorphOptions.preset_high_quality().copy_with(show_progress=False) if kw is None else MorphOptions(show_progress=False, **kw)
    t = time.perf_counter()
    c = morph_geometries(g, v, target_density=td, options=o)
    e = c.get_errors(); out = list(c.get_geometry()); sh = shapes(C, out)
    print(f"{label:24s} {c.status.name:10s} it {c.niterations:5d} max {float(e.max_error_pct):8.3g}% mean {float(e.mean_error_pct):6.3g}% {time.perf_counter()-t:5.0f} s invalid {sum(not x.is_valid for x in out)} "
          + " ".join(f"{k[:6]} {s}" for k, s in sh.items() if k[:5] in ("Antar", "Green", "Alask", "Japan")), flush=True)
