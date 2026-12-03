"""Measures for every layout the owner judged, plus the new ones (cached), written to measures.csv.

Includes round 3 "holes filled afterwards" (the fill of fill_last.py, copied) for the maps where the
owner judged the fill worse.

    uv run python verdicts.py [maps...]
"""
import csv
import pickle
import sys

import numpy as np

import common as K
import rules3 as H


def fill(m3, start, limit):
    """fill_last.fill on a round-2 result: best chain move until no hole is left."""
    T = start
    m3.limit = limit
    for _ in range(30):
        n = sum(map(len, m3.holes(T)))
        if not n:
            break
        cands = [T2 for T2 in m3.chains(T) if sum(map(len, m3.holes(T2))) < n]
        if not cands:
            break
        best = min(cands, key=m3.score)
        if not np.isfinite(m3.score(best)):
            break
        T = best
    return T


if __name__ == "__main__":
    cases = sys.argv[1:] or K.DEV + K.HOLDOUT
    rows = []
    for case in cases:
        data = K.load(case)
        ex = K.run_existing(data)
        ref = K.Reference(data, K.morphed(case, data))
        mp, tr, _, _ = ex["tiles"]
        cached = pickle.loads((K.HERE / "cache" / f"{case}_res.pkl").read_bytes())
        lays = {k: (ex[k][0], ex[k][1], ex[k][2]) for k in ("tiles", "round2", "grid")}
        for k in ("lap", "milp"):
            lays[k] = (mp, tr, cached[k])
        if case in ("states", "africa", "s-america", "asia"):
            m2, tr2, T2 = lays["round2"]
            m3 = H.Map3(data, tr2)
            lays["round2+fill"] = (m2, tr2, fill(m3, T2, m2.limit))
        for k, (m_, t_, T_) in lays.items():
            m = K.measures(m_, t_, T_, ref)
            rows.append(dict(map=case, layout=k, **{c: round(v, 3) if isinstance(v, float) else v for c, v in m.items()}))
            print(f"{case:9s} {k:11s} {K.short(m)}", flush=True)
        (K.HERE / "cache" / f"{case}_fill.pkl").write_bytes(pickle.dumps({k: v[2] for k, v in lays.items()}))
    with open(K.HERE / f"measures_{'_'.join(cases) if len(cases) < 4 else 'all'}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
