"""Solver input on the sphere: plain, log, ratio. Arguments: grid case [case ...]."""
import sys
from common import run

grid = int(sys.argv[1])
for case in sys.argv[2:]:
    for form in (None, "log", "ratio"):
        run("sphere", case, grid, form)
