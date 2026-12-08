"""Isolated repair_contiguity: base (origin/main) vs patch on synthetic and Voronoi-derived labelings.

Both module versions are loaded from file; adjacency is passed in, so no package import is needed.
Output: data/isolated.jsonl (one row per instance) and a printed summary.
"""

import importlib.util
import signal
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

LIMIT = 20  # seconds per call; a timeout is recorded with left=999


class Timeout(Exception):
    pass


def _alarm(*a):
    raise Timeout


signal.signal(signal.SIGALRM, _alarm)
ROOT = Path(__file__).resolve().parents[2]


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m
    spec.loader.exec_module(m)
    return m


BASE = load(ROOT / "measurements/c7/base/src/carto_flow/geo_utils/contiguity.py", "cbase")
PATCH = load(ROOT / "src/carto_flow/geo_utils/contiguity.py", "cpatch")


def square(r, c):
    adj = [set() for _ in range(r * c)]
    for i in range(r):
        for j in range(c):
            k = i * c + j
            if j + 1 < c:
                adj[k].add(k + 1); adj[k + 1].add(k)
            if i + 1 < r:
                adj[k].add(k + c); adj[k + c].add(k)
    return adj, np.array([[j, i] for i in range(r) for j in range(c)], float)


def hexa(r, c):
    adj = [set() for _ in range(r * c)]
    pts = []
    for i in range(r):
        for j in range(c):
            pts.append([j + 0.5 * (i % 2), i * 0.866])
            k = i * c + j
            nbs = [(i, j + 1), (i + 1, j)]
            nbs.append((i + 1, j + (1 if i % 2 else -1)))
            for a, b in nbs:
                if 0 <= a < r and 0 <= b < c:
                    adj[k].add(a * c + b); adj[a * c + b].add(k)
    return adj, np.array(pts)


def delaunay(n, seed):
    from scipy.spatial import Delaunay

    rng = np.random.default_rng(seed)
    pts = rng.random((n, 2))
    tri = Delaunay(pts)
    adj = [set() for _ in range(n)]
    for s in tri.simplices:
        for a in range(3):
            for b in range(a + 1, 3):
                adj[s[a]].add(s[b]); adj[s[b]].add(s[a])
    return adj, pts


def labeling(pts, k, noise, seed):
    """K compact groups (k-means on points), then a fraction `noise` of positions get a random label swap."""
    from scipy.cluster.vq import kmeans2

    rng = random.Random(seed)
    xn = (pts - pts.mean(0)) / pts.std()
    _, lab = kmeans2(xn, k, minit="++", seed=seed)
    lab = [int(x) for x in lab]
    n = len(lab)
    for _ in range(int(noise * n)):
        i, j = rng.randrange(n), rng.randrange(n)
        lab[i], lab[j] = lab[j], lab[i]
    return lab


def pieces(adj, slot_of, groups):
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
            st = [s0]; seen.add(s0)
            while st:
                x = st.pop()
                for y in adj[x]:
                    if y in sl and y not in seen:
                        seen.add(y); st.append(y)
    return tot - len(set(final))  # extra pieces


def main():
    out = Path(ROOT / "measurements/c7/data/isolated.jsonl")
    out.write_text("")
    lattices = {
        "square10x10": square(10, 10), "square15x20": square(15, 20), "square20x25": square(20, 25),
        "hex10x10": hexa(10, 10), "hex15x20": hexa(15, 20), "hex20x25": hexa(20, 25),
    }
    for n in (60, 150, 400):
        for s in range(2):
            lattices[f"delaunay{n}_{s}"] = delaunay(n, s)
    rows = []
    for lname, (adj, pts) in lattices.items():
        n = len(adj)
        for k in (4, 8, max(12, n // 12)):
            for noise in (0.03, 0.08, 0.2):
                for seed in range(4):
                    g = labeling(pts, k, noise, seed)
                    for mcp in (20, 60):
                        res = {}
                        for name, mod in (("base", BASE), ("patch", PATCH)):
                            t = time.perf_counter()
                            signal.alarm(LIMIT)
                            try:
                                so, disc = mod.repair_contiguity(None, g, adjacency=adj, max_candidate_paths=mcp)
                            except Timeout:
                                so, disc = np.arange(n), [None] * 999
                            signal.alarm(0)
                            res[name] = (time.perf_counter() - t, so, disc)
                        row = dict(lattice=lname, n=n, k=k, noise=noise, seed=seed, mcp=mcp,
                                   n_disc_before=len(BASE.repair_contiguity(None, g, adjacency=adj, max_passes=0)[1]),
                                   same_slot=bool(np.array_equal(res["base"][1], res["patch"][1])))
                        for name in ("base", "patch"):
                            t, so, disc = res[name]
                            row[f"t_{name}"] = t
                            row[f"left_{name}"] = len(disc)
                            row[f"extra_{name}"] = pieces(adj, so, g)
                        rows.append(row)
                        with open(out, "a") as fh:
                            fh.write(json.dumps(row) + "\n")
        print(lname, len(rows), flush=True)


if __name__ == "__main__":
    main()
