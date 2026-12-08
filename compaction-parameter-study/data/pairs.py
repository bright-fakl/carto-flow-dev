import numpy as np, shapely, sys
from analyze import *

case = sys.argv[1] if len(sys.argv) > 1 else "sa"
cut = (sys.argv[2] != "nocut") if len(sys.argv) > 2 else True
old = (sys.argv[3] == "old") if len(sys.argv) > 3 else False
nm = names[case]
g0, tol, pl0 = lib.start_info(case)
area = shapely.area(g0)
vs = K[::-1]
runs = seq(case, "stk", vs, "stickiness", {"old": old, "cut": cut})
allp = set(pl0)
for r in runs: allp |= set(r[0]["pl"])
print("k:", vs)
rows = []
for p in sorted(allp, key=lambda p: -pl0.get(p, 0)):
    i, j = p
    L0 = pl0.get(p, 0)
    sm = min(area[i], area[j])
    rel = L0 / np.sqrt(sm)
    Ls = [r[0]["pl"].get(p, 0.0) / 1e3 for r in runs]
    tag = "" if p in pl0 else "NEW"
    rows.append((f"{nm[i][:9]}-{nm[j][:9]}", L0 / 1e3, rel, Ls, tag))
for n, L0, rel, Ls, tag in rows:
    if case != "sa" and not (min(Ls) < 0.3 * L0 or tag): continue
    print(f"{n:20s} L0={L0:6.0f} rel={rel:5.2f} " + " ".join(f"{x:5.0f}" for x in Ls) + " " + tag)
