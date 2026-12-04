"""cProfile of one st4 run: uv run python prof4.py <case> <config>"""
import cProfile
import pstats
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import bench4 as B  # noqa: E402
import experiment as E  # noqa: E402
import st4  # noqa: E402

case, cfg = sys.argv[1], sys.argv[2]
kw = dict(E.BASE, **E.VARIANTS["k1"], **B.CONFIGS[cfg])
flow, vals = E.geoms_of(case, "flow"), E.CASES[case]["values"]
st4.run(E.geoms_of("eq-s-america", "flow"), E.CASES["eq-s-america"]["values"], **dict(kw, max_rounds=1, max_iter=5))
pr = cProfile.Profile()
t = time.perf_counter()
pr.enable()
_, st = st4.run(flow, vals, **kw)
pr.disable()
print("seconds", round(time.perf_counter() - t, 1), "vertices", st["n_vertices"], "iterations", st["iterations"])
print({k: round(v, 1) for k, v in st["timers"].items()})
pstats.Stats(pr).sort_stats("tottime").print_stats(25)
