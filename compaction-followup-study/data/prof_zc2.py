"""Profile ZC2 (zc2.py, defaults: strength 0.3, coast weight 30, stickiness 1, release 0.05, 5 steps).

usage: python prof_zc2.py CASE [STRENGTH COAST_WEIGHT]
"""

import cProfile
import os
import pstats
import sys

os.environ.setdefault("NUMBA_NUM_THREADS", "2")

import lib2  # noqa: E402, F401
import zc2  # noqa: E402

case = sys.argv[1]
kw = dict(strength=float(sys.argv[2]), coast_weight=float(sys.argv[3])) if len(sys.argv) > 3 else {}
zc2.run_z("sa", strength=0.1, steps=1)  # compile the kernels
pr = cProfile.Profile()
pr.enable()
g, dt, st = zc2.run_z(case, **kw)
pr.disable()
print(case, kw, "time", round(dt, 1), st)
pstats.Stats(pr).sort_stats("cumtime").print_stats(30)
