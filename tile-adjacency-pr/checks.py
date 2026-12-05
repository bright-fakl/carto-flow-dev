"""Additional numbers of summary.md; same environment as measure.py (run after it).

    python checks.py noise | mapping | sea
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.sparse.csgraph import shortest_path

import harness as H
from lib import borders, key, matrix_of, run, touching
from carto_flow.symbol_cartogram.adjacency import compute_adjacency
from carto_flow.symbol_cartogram.layouts.tiles import _links, _single

HERE = Path(__file__).resolve().parent
warnings.simplefilter("ignore")


def noise():
    """Borders touching with six sets of annealing seeds, and means over the five random edits."""
    real = _single.anneal
    for case in ["states", "co:Washington", "co:South Carolina"]:
        data = H.load(case)
        n, original = len(data["gdf"]), borders(data["gdf"])
        for variant, m in (("none", None), ("binary", matrix_of(n, original))):
            kept = []
            for k in range(6):
                _single.anneal = lambda t, s, r, mv, hi, lo, seed, k=k: real(t, s, r, mv, hi, lo, seed + 100 * k)
                kept.append(len(touching(run(data, m), original)))
            print(case, variant, kept, flush=True)
    _single.anneal = real
    rows = json.loads((HERE / "measures.json").read_text())
    for case, k in (("states", 10), ("co:Washington", 8), ("co:South Carolina", 8)):
        for kind in (f"+{k} -{k}", f"+{k}", f"-{k}"):
            for ref in ("vs no matrix", "vs unedited"):
                sel = [rows[case][f"{kind} seed {s}, {ref}"] for s in range(5)]
                mean = lambda f: np.mean([r[f] for r in sel])
                print(f"{case:18s} {kind:7s} {ref:13s} added {mean('added_base'):.1f}->{mean('added_new'):.1f}/{mean('n_added'):.0f} "
                      f"removed {mean('removed_base'):.1f}->{mean('removed_new'):.1f}/{mean('n_removed'):.0f} "
                      f"unchanged {mean('kept_base'):.1f}->{mean('kept_new'):.1f}/{mean('n_kept'):.0f} moved {mean('moved'):.0f}")


def mapping():
    """Weight rules for matrices of values between 0 and 1: full from 0.25 (used), median pair, linear."""
    real = _links.link_strengths

    def sym(adjacency):
        m = np.maximum(adjacency, adjacency.T).astype(float)
        np.fill_diagonal(m, 0)
        return m

    def median(adjacency, n):
        m = sym(adjacency)
        values = m[np.triu(m, 1) > 0]
        return np.minimum(m / np.median(values), 1) if len(values) else m

    rules = {"full from 0.25": real, "median": median, "linear": lambda a, n: sym(a)}
    total = {}
    for case in ["states", "europe", "africa", "co:Washington", "co:South Carolina", "ny", "ca"]:
        data = H.load(case)
        base = run(data)
        runs = [("no matrix", real, None), ("binary", real, "binary")]
        runs += [(f"{mode}, {rule}", f, mode) for mode in ("weighted", "area_weighted") for rule, f in rules.items()]
        line = [case]
        for name, f, mode in runs:
            _links.link_strengths = f
            r = base if mode is None else run(data, compute_adjacency(data["gdf"], mode=mode))
            row = H.measure(data, r["got"], r["tr"])
            same = np.mean(r["where"] == base["where"])
            line.append(f"{name}: kept {row['kept']} false {row['false']} same tile as no matrix {same:.0%}")
            total.setdefault(name, np.zeros(2, dtype=int))
            total[name] += (row["kept"], row["false"])
        print("\n  ".join(line), flush=True)
    _links.link_strengths = real
    print("total over the 7 maps (kept, false):")
    for name, value in total.items():
        print(f"  {name}: {value[0]}, {value[1]}")


def sea():
    """Single links between separate land masses of Europe."""
    data = H.load("europe")
    names, n = list(data["gdf"]["name"]), len(data["gdf"])
    original = borders(data["gdf"])
    base = run(data, matrix_of(n, original))
    hops = shortest_path(base["tr"].adjacency.astype(float), unweighted=True)
    for a, b in [("United Kingdom", "France"), ("Denmark", "Sweden"), ("Iceland", "Norway"), ("Iceland", "United Kingdom")]:
        i, j = names.index(a), names.index(b)
        r = run(data, matrix_of(n, original | {key(i, j)}))
        print(f"{a}-{b}: tile steps unedited {hops[base['where'][i], base['where'][j]]:.0f}, with the link "
              f"{hops[r['where'][i], r['where'][j]]:.0f}; changed regions {int((r['where'] != base['where']).sum())}")


{"noise": noise, "mapping": mapping, "sea": sea}[sys.argv[1]]()
