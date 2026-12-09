"""Restart limit (issue 202): continuation and multiresolution cases of q7_case_set.py with one constant for the
floor and the restart limit ("single"). Writes q8_restart.json."""
import json, os
from pathlib import Path
import carto_flow.flow_cartogram.stepsize as ss
here = Path(__file__).resolve().parent
src = Path("/home/fakl/carto-flow-dev/flow-plateau-study/data/q7_case_set.py").read_text()
ns = {"__file__": str(here / "q7.py"), "__name__": "q7"}
s = src.split("\ncases = []")[0]
assert "n_iter=300" in s
exec(s.replace("n_iter=300", "n_iter=500"), ns)
V = {"current": (0.125, 0.125), "floor1e-5": (1e-5, 0.125), "single": (1e-5, 1e-5)}
multires, cont = ns["multires"], ns["cont"]
cases = [(f"multires states {l}", multires, ("states", t)) for l, t in ((".5/1", (0.005, 0.01)), (".2/.4", (0.002, 0.004)))]
cases += [(f"multires districts {l}", multires, ("districts", t)) for l, t in (("default", None), (".5/1", (0.005, 0.01)), (".2/.4", (0.002, 0.004)))]
for name in ("states", "districts"):
    cases.append((f"cont {name} 5/20 -> .5/1", cont, (name, 256, (0.05, 0.2), (0.005, 0.01))))
    cases.append((f"cont {name} 1/2 -> .1/.2", cont, (name, 256, (0.01, 0.02), (0.001, 0.002))))
    cases.append((f"cont {name} .1/.2 -> .1/.2 (already converged)", cont, (name, 256, (0.001, 0.002), (0.001, 0.002))))
out = {}
for label, fn, args in cases:
    for v, (floor, restart) in V.items():
        ss.FLOOR, ss.RESTART_FLOOR = floor, restart
        out.setdefault(label, {})[v] = fn(*args)
    print(f"{label:46s}", " | ".join(f"{v} {' '.join(map(str, r))}" for v, r in out[label].items()), flush=True)
    (here / "q8_restart.json").write_text(json.dumps(out, indent=1))
