"""cProfile of one v3 run: uv run python prof.py <case> <variant>"""
import cProfile
import pstats
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "v2"))
import experiment as E  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import st3  # noqa: E402

case, vn = sys.argv[1], sys.argv[2]
kw = dict(E.BASE, **E.VARIANTS[vn])
flow, vals = E.geoms_of(case, "flow"), E.CASES[case]["values"]
pr = cProfile.Profile()
t = time.perf_counter()
pr.enable()
_, st = st3.run(flow, vals, **kw)
pr.disable()
print("seconds", round(time.perf_counter() - t, 1), "vertices", st["n_vertices"], "parts", "iterations", st["iterations"])
print({k: round(v, 1) for k, v in st["timers"].items()})
pstats.Stats(pr).sort_stats("tottime").print_stats(18)
