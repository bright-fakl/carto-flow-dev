"""Which pairs flip between a run and its neighbor run, per sweep value."""
import sys

import lib2
import sweep2
from analyze2 import load

method, case, par = sys.argv[1], sys.argv[2], sys.argv[3]
R = load(method, case)
nm = lib2.names(case)
vals, nf = sweep2.SWEEPS[par]
for v in vals:
    a, b = R[("sweep", par, v)][0], R[("neighbor", par, nf(v))][0]
    sa, sb = set(a["pl"]), set(b["pl"])
    d = [(nm[i][:10], nm[j][:10], "run" if (i, j) in sa else "nb") for i, j in sa ^ sb]
    st = a.get("stats", {})
    print(f"{v:6}: lost {[(nm[i][:8], nm[j][:8]) for i, j in a['lostp']]} gained {[(nm[i][:8], nm[j][:8]) for i, j in a['gainedp']]}")
    print(f"        flips {d}  stats {st}")
