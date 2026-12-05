"""Effect of a supplied adjacency matrix on the tiles layout.

Run from a carto-flow checkout of feat/tiles-adjacency::

    PYTHONPATH=<carto-flow-dev>/tile-quality:<carto-flow-dev>/tile-design-study:\
<carto-flow-dev>/tile-rules-prototype:<carto-flow-dev>/tile-references uv run python measure.py

Writes measures.txt, measures.json and runs.pkl next to this script.
"""
import json
import pickle
from pathlib import Path

import numpy as np
from scipy.sparse import csr_array
from scipy.sparse.csgraph import shortest_path

import harness as H
from lib import (FAR, GROUPED, HAND, LINK_COUNT, PLAIN, SEA, borders, key, matrix_of, pairs_of, random_edit, run, touching)
from carto_flow.symbol_cartogram.adjacency import compute_adjacency

HERE = Path(__file__).resolve().parent


def step_of(tr):
    adj = tr.adjacency.tocsr()
    t = int(np.argmax(np.diff(adj.indptr)))
    c = np.asarray(tr.centers)
    return float(np.linalg.norm(c[t] - c[adj.indices[adj.indptr[t]]]))


def describe(data, r, base, supplied):
    m = H.measure(data, r["got"], r["tr"])
    c, step = np.asarray(r["tr"].centers), step_of(r["tr"])
    moved = np.linalg.norm(c[r["where"]] - c[base["where"]], axis=1) / step
    sup = touching(r, supplied)
    have = {i for p in supplied for i in p}
    return dict(supplied=len(supplied), supplied_touch=len(sup), supplied_touch_base=len(touching(base, supplied)),
                borders=m["pairs"], borders_touch=m["kept"], lone=m["lone"],
                lone_supplied=len(have - {i for p in sup for i in p}), false=m["false"], split=m["split"],
                holes=m["holes"], land_holes=m["land_holes"], moved=int((moved > 0.1).sum()),
                mean_move=float(moved.mean()), max_move=float(moved.max()), seconds=r["seconds"])


rows, runs = {}, {}
out = open(HERE / "measures.txt", "w")


def say(text=""):
    print(text, flush=True)
    out.write(text + "\n")
    out.flush()


def record(case, variant, data, r, base, supplied, extra=None, note=""):
    row = describe(data, r, base, supplied)
    row.update(extra or {})
    rows.setdefault(case, {})[variant] = row
    runs.setdefault(case, {})[variant] = dict(where=r["where"], supplied=supplied)
    say(f"{variant:24s} supplied touching {row['supplied_touch_base']:3d} -> {row['supplied_touch']:3d} of {row['supplied']:3d} | "
        f"borders {row['borders_touch']}/{row['borders']} lone {row['lone']} (supplied {row['lone_supplied']}) "
        f"false {row['false']} split {row['split']} holes {row['holes']}({row['land_holes']}) "
        f"moved {row['moved']} mean {row['mean_move']:.2f} max {row['max_move']:.1f} | {row['seconds']:.1f}s {note}")


def edit_detail(base, r, kept, added, removed):
    return {f"{name}_{when}": len(touching(x, s)) for name, s in (("kept", kept), ("added", added), ("removed", removed))
            for when, x in (("base", base), ("new", r))} | dict(n_kept=len(kept), n_added=len(added), n_removed=len(removed))


def edit_note(e):
    return (f"| added {e['added_base']}->{e['added_new']}/{e['n_added']} removed {e['removed_base']}->{e['removed_new']}/{e['n_removed']} "
            f"unchanged {e['kept_base']}->{e['kept_new']}/{e['n_kept']}")


def edited(case, variant, data, reference, base, original, added, removed):
    """Run the binary matrix of original - removed + added; compare with *reference* and *base*."""
    n = len(data["gdf"])
    added, removed = set(added), set(removed)
    supplied = (original - removed) | added
    r = run(data, matrix_of(n, supplied))
    for label, ref in (("vs no matrix", base), ("vs unedited", reference)):
        e = edit_detail(ref, r, original - removed, added, removed)
        record(case, f"{variant}, {label}", data, r, ref, supplied, e, edit_note(e))
    runs[case][variant] = dict(where=r["where"], supplied=supplied, added=added, removed=removed)


for case in PLAIN:
    data = H.load(case)
    gdf, n = data["gdf"], len(data["gdf"])
    original = borders(gdf)
    base = run(data)
    say(f"\n== {case}: {n} regions, one tile per region")
    runs[case] = {}
    record(case, "no matrix", data, base, base, original)
    runs[case]["_data"] = dict(base=base["where"], original=original)
    for mode in ("binary", "weighted"):
        mat = compute_adjacency(gdf, mode=mode)
        record(case, f"geometric {mode}", data, run(data, mat), base, pairs_of(mat))
    binary = run(data, matrix_of(n, original))
    record(case, "borders binary", data, binary, base, original)
    if case in LINK_COUNT:
        k = LINK_COUNT[case]
        for seed in range(5):
            add, drop = random_edit(n, original, k, seed)
            edited(case, f"+{k} -{k} seed {seed}", data, binary, base, original, add, drop)
            edited(case, f"+{k} seed {seed}", data, binary, base, original, add, [])
            edited(case, f"-{k} seed {seed}", data, binary, base, original, [], drop)
    if case == "states":
        names = list(gdf["State Name"])
        idx = lambda pairs: [key(names.index(a), names.index(b)) for a, b in pairs]
        add, drop = idx(HAND["add"]), idx(HAND["remove"])
        assert not set(add) & original and set(drop) <= original
        edited(case, "hand edits", data, binary, base, original, add, drop)
        edited(case, "far links", data, binary, base, original, idx(FAR), [])
        for p in idx(FAR):
            edited(case, f"far {names[p[0]]}-{names[p[1]]}", data, binary, base, original, [p], [])
    if case == "europe":
        names = list(gdf["name"])
        for variant, links in SEA.items():
            add = [key(names.index(a), names.index(b)) for a, b in links]
            assert not set(add) & original
            edited(case, f"sea {variant}", data, binary, base, original, add, [])

for case in GROUPED:
    data = H.load(case)
    gdf, n = data["gdf"], len(data["gdf"])
    original = borders(gdf)
    unit = np.asarray(data["unit"])
    base = run(data)
    say(f"\n== {case}: {n} regions in {unit.max() + 1} groups")
    runs[case] = {}
    record(case, "no matrix", data, base, base, original)
    runs[case]["_data"] = dict(base=base["where"], original=original, unit=unit)
    for variant, mat in (("geometric binary", compute_adjacency(gdf, mode="binary")),
                         ("geometric weighted", compute_adjacency(gdf, mode="weighted")),
                         ("borders binary", matrix_of(n, original))):
        supplied = pairs_of(mat)
        r = run(data, mat)
        for u in range(unit.max() + 1):
            assert set(r["where"][unit == u]) == set(base["where"][unit == u]), "group tiles changed"
        within = {p for p in supplied if unit[p[0]] == unit[p[1]]}
        cross = supplied - within
        e = dict(within=len(within), within_base=len(touching(base, within)), within_new=len(touching(r, within)),
                 cross=len(cross), cross_base=len(touching(base, cross)), cross_new=len(touching(r, cross)))
        record(case, variant, data, r, base, supplied, e,
               f"| within {e['within_base']}->{e['within_new']}/{e['within']} across {e['cross_base']}->{e['cross_new']}/{e['cross']}")
    if case == "divisions":
        hops = shortest_path(csr_array(matrix_of(n, original)), unweighted=True, directed=False)
        near = [(a, b) for a in range(n) for b in range(a + 1, n) if hops[a, b] == 2 and unit[a] == unit[b]]
        binary = run(data, matrix_of(n, original))
        edited(case, "added within groups", data, binary, base, original, near[:: max(1, len(near) // 8)][:8], [])

(HERE / "measures.json").write_text(json.dumps(rows, indent=1))
(HERE / "runs.pkl").write_bytes(pickle.dumps(runs))
