"""Replay captured repair_contiguity inputs (real Voronoi cells + groups) through base and patch.

Identical input, so differences are due to the patch only.  Writes data/replay.jsonl.
"""

import importlib.util
import json
import pickle
import signal
import sys
import time
from pathlib import Path

import numpy as np
import shapely

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from carto_flow.geo_utils.adjacency import contact_tolerance, find_bordering_pairs  # noqa: E402


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


BASE = load(ROOT / "measurements/c7/base/src/carto_flow/geo_utils/contiguity.py", "cbase")
PATCH = load(ROOT / "src/carto_flow/geo_utils/contiguity.py", "cpatch")


class Timeout(Exception):
    pass


def _alarm(*a):
    raise Timeout


signal.signal(signal.SIGALRM, _alarm)


def extra_pieces(adj, slot_of, groups):
    final = [None] * len(groups)
    for d, s in enumerate(slot_of):
        final[int(s)] = groups[d]
    tot = 0
    for g in set(final):
        sl = {s for s, x in enumerate(final) if x == g}
        seen = set()
        for s0 in sl:
            if s0 in seen:
                continue
            tot += 1
            st = [s0]
            seen.add(s0)
            while st:
                x = st.pop()
                for y in adj[x]:
                    if y in sl and y not in seen:
                        seen.add(y)
                        st.append(y)
    return tot - len(set(final))


rows = []
for pkl in sorted((ROOT / "measurements/c7/data/capture").glob("*.pkl")):
    with open(pkl, "rb") as fh:
        k = 0
        while True:
            try:
                wkb, groups, kw = pickle.load(fh)
            except EOFError:
                break
            cells = [shapely.from_wkb(w) for w in wkb]
            n = len(cells)
            tol = contact_tolerance(cells)
            adj = [set() for _ in range(n)]
            for i, j, _ in find_bordering_pairs(cells, buffer=tol, min_length=tol):
                adj[i].add(j)
                adj[j].add(i)
            for mcp in (20, 60):
                res = {}
                for name, mod in (("base", BASE), ("patch", PATCH)):
                    signal.alarm(60)
                    t = time.perf_counter()
                    try:
                        so, disc = mod.repair_contiguity(None, groups, adjacency=adj, max_candidate_paths=mcp)
                        to = False
                    except Timeout:
                        so, disc, to = np.arange(n), [None], True
                    signal.alarm(0)
                    res[name] = (time.perf_counter() - t, so, disc, to)
                before = len(BASE.repair_contiguity(None, groups, adjacency=adj, max_passes=0)[1])
                row = {
                    "file": pkl.stem,
                    "call": k,
                    "mcp": mcp,
                    "n": n,
                    "sat_before": before,
                    "same_slot": bool(np.array_equal(res["base"][1], res["patch"][1])),
                }
                for name in ("base", "patch"):
                    t, so, disc, to = res[name]
                    row.update({f"t_{name}": t, f"left_{name}": len(disc), f"extra_{name}": extra_pieces(adj, so, groups),
                                f"timeout_{name}": to})
                rows.append(row)
            k += 1
with open(ROOT / "measurements/c7/data/replay.jsonl", "w") as f:
    for r in rows:
        f.write(json.dumps(r) + "\n")
print(len(rows), "rows")
