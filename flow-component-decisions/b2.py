"""The island rule: every variant on the given cases. Arguments: domain grid form case [case ...]."""
import sys
from common import RULES, run

domain, grid, form = sys.argv[1], int(sys.argv[2]), sys.argv[3]
for case in sys.argv[4:]:
    for rule in RULES:
        run(domain, case, grid, form, rule)
