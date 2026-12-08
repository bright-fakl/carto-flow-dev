"""Profile the baseline M (mbo.py) on equal-area South America.

usage: python prof_m.py STRENGTH COAST_WEIGHT
"""

import cProfile
import pstats
import sys

import lib2  # noqa: F401
import mbo

kw = dict(strength=float(sys.argv[1]), coast_weight=float(sys.argv[2]))
pr = cProfile.Profile()
pr.enable()
g, dt, st = mbo.run_m("sa", **kw)
pr.disable()
print(kw, "time", round(dt, 1), st)
pstats.Stats(pr).sort_stats("tottime").print_stats(14)
