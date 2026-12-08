"""Extra measures of study 5 from data/metrics5.pkl: what explains Brazil's coast share (release or q), Brazil lost
sets not reached by any release at q = 0, and nesting along release at q = 0.

usage: python extra5.py   writes data/extra.txt
"""

import os
import pickle

import numpy as np

from analyze5 import QS_SA, RELS_SA, SETTINGS, VARIANTS, BR

H = os.path.dirname(os.path.abspath(__file__))
D = pickle.load(open(f"{H}/data/metrics5.pkl", "rb"))
M, S = D["metrics"], D["summary"]
NAMES = ['Arge', 'Chil', 'Falk', 'Urug', 'Braz', 'Boli', 'Peru', 'Colo', 'Vene', 'Guya', 'Suri', 'Ecua', 'Para']
out = []


def P(*x):
    out.append(" ".join(str(v) for v in x))


def get(s, cw, mode, w, q, rel):
    return M[("sa", s, cw, "none", 0.0, 0.0, rel)] if q == 0 else M[("sa", s, cw, mode, w, q, rel)]


def r2(X, y, cols):
    Z = np.column_stack([np.ones(len(y))] + [X[:, c] for c in cols])
    beta, *_ = np.linalg.lstsq(Z, y, rcond=None)
    tot = ((y - y.mean()) ** 2).sum()
    return 1 - ((y - Z @ beta) ** 2).sum() / tot


def brl(m):
    return frozenset(p for p in m["lost"] if BR in p)


for s, cw in SETTINGS["sa"]:
    P(f"\n==== sa strength {s:g} coast_weight {cw:g}")
    none = {rel: get(s, cw, None, 0, 0, rel) for rel in RELS_SA}
    nb = {rel: brl(none[rel]) for rel in RELS_SA}
    nn = sum(not (none[a]["lost"] <= none[b]["lost"]) for a, b in zip(RELS_SA, RELS_SA[1:]))
    P(f"q = 0 along release: non-nested steps {nn}/4; Brazil share by release "
      + " ".join(f"{none[r]['f'][BR]:.2f}" for r in RELS_SA))
    for mode, w in VARIANTS["sa"]:
        X = np.array([(RELS_SA.index(r), q) for r in RELS_SA for q in QS_SA], float)
        y = np.array([get(s, cw, mode, w, q, r)["f"][BR] for r in RELS_SA for q in QS_SA])
        cells = [(r, q) for r in RELS_SA for q in QS_SA if q > 0]
        bnovel = [(r, q) for r, q in cells if brl(get(s, cw, mode, w, q, r)) not in nb.values()]
        bsame = sum(brl(get(s, cw, mode, w, q, r)) == nb[r] for r, q in cells)
        changed = [(r, q) for r, q in cells if get(s, cw, mode, w, q, r)["lost"] != none[r]["lost"]]
        fewer = sum(len(get(s, cw, mode, w, q, r)["lost"]) < len(none[r]["lost"]) for r, q in changed)
        more = sum(len(get(s, cw, mode, w, q, r)["lost"]) > len(none[r]["lost"]) for r, q in changed)
        qchg = sorted({q for r, q in changed})
        # minimum Brazil share over release at fixed q (the guarantee)
        mins = [min(get(s, cw, mode, w, q, r)["f"][BR] for r in RELS_SA) for q in QS_SA]
        P(f"{mode} {w:g}: Brazil share R2 ~release {r2(X, y, [0]):.2f} ~q {r2(X, y, [1]):.2f} ~both {r2(X, y, [0, 1]):.2f};"
          f" min Brazil share over release at q " + " ".join(f"{q:g}:{v:.2f}" for q, v in zip(QS_SA, mins)))
        P(f"   cells (q>0) whose lost set differs from q=0 at same release: {len(changed)}/20 (fewer {fewer}, more "
          f"{more}, same count {len(changed) - fewer - more}); q values: {qchg}; Brazil lost set same as q=0 same release "
          f"{bsame}/20; Brazil lost set reached by no release at q=0: {len(bnovel)}/20 "
          + "; ".join(f"r{r:g} q{q:g}: {','.join(sorted(NAMES[b if a == BR else a] for a, b in brl(get(s, cw, mode, w, q, r)))) or '-'}"
                      for r, q in bnovel))
# floor-added Brazil links: lost at (r, q) but not at (r, 0); is each also lost by some larger release at q = 0?
P("\n==== Brazil links the floor adds / keeps relative to q = 0 at the same release")
for s, cw in SETTINGS["sa"]:
    none_b = {rel: brl(get(s, cw, None, 0, 0, rel)) for rel in RELS_SA}
    for mode, w in VARIANTS["sa"]:
        adds, kept = [], []
        for r in RELS_SA:
            for q in QS_SA[1:]:
                b = brl(get(s, cw, mode, w, q, r))
                for p in sorted(b - none_b[r]):
                    larger = [x for x in RELS_SA if x > r and p in none_b[x]]
                    adds.append(f"r{r:g} q{q:g} {NAMES[p[1] if p[0] == BR else p[0]]}"
                                + (f" (q0 at r{larger[0]:g})" if larger else " (no larger-release q0 run)"))
                for p in sorted(none_b[r] - b):
                    kept.append(f"r{r:g} q{q:g} {NAMES[p[1] if p[0] == BR else p[0]]}")
        P(f"sa {s:g}/{cw:g} {mode} {w:g}: floor adds {len(adds)}: {'; '.join(adds)}")
        P(f"     floor keeps {len(kept)}: {'; '.join(kept)}")
open(f"{H}/data/extra.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
