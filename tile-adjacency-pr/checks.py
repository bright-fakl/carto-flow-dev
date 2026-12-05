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
    """Weighted geometric matrix: strength relative to the median pair (used) or to the largest entry."""
    real = _links.link_strengths

    def largest(adjacency, n):
        m = np.maximum(adjacency, adjacency.T).astype(float)
        np.fill_diagonal(m, 0)
        return m / m.max() if m.max() > 0 else m

    for case in ["states", "europe", "co:Washington", "co:South Carolina", "africa", "ny", "ca", "divisions",
                 "group:midatlantic", "group:southwest", "group:newengland"]:
        data = H.load(case)
        weighted = compute_adjacency(data["gdf"], mode="weighted")
        line = [case]
        for name, f, m in (("none", real, None), ("largest", largest, weighted), ("median", real, weighted)):
            _links.link_strengths = f
            row = H.measure(data, (r := run(data, m))["got"], r["tr"])
            line.append(f"{name}: kept {row['kept']}/{row['pairs']} false {row['false']} lone {row['lone']}")
        print(" | ".join(line), flush=True)
    _links.link_strengths = real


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
