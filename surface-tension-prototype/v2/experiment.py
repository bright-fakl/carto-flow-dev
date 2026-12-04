"""Run the v2 post-pass on the test cases.

uv run python experiment.py <case,...> <variant,...>    writes data/res_<case>_<variant>.pkl and appends data/metrics.jsonl
"""
import json
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import shapely

sys.path.insert(0, str(Path(__file__).parent))
import st2  # noqa: E402

HERE = Path(__file__).parent
DATA = HERE / "data"
CASES = pickle.loads((DATA / "cases.pkl").read_bytes())

BASE = dict(s=0.3, mu=30.0, form="foam", spike=0.7, max_rounds=40)
VARIANTS = {  # stickiness k = 2 - lam
    "k1": dict(lam=1.0),
    "k0.5": dict(lam=1.5),
    "k0.2": dict(lam=1.8),
    "k0": dict(lam=2.0),
    "k1-nogate": dict(lam=1.0, spike=None),
    "k0.5-nogate": dict(lam=1.5, spike=None),
    "k1-mu1": dict(lam=1.0, mu=1.0),
    "k0.5-mu1": dict(lam=1.5, mu=1.0),
    "k0-mu1": dict(lam=2.0, mu=1.0),
    "s0.7-k1-mu1": dict(lam=1.0, mu=1.0, s=0.7),
    "s0.7-k0-mu1": dict(lam=2.0, mu=1.0, s=0.7),
    "s0.7-k0-mu1-q2": dict(lam=2.0, mu=1.0, s=0.7, form="q2"),
}


def geoms_of(case, key):
    return [shapely.from_wkb(b) for b in CASES[case][key]]


def adjacency(geoms):
    g = np.asarray(geoms, dtype=object)
    i, j = shapely.STRtree(g).query(g, predicate="intersects")
    k = i < j
    i, j = i[k], j[k]
    L = shapely.length(shapely.intersection(g[i], g[j]))
    scale = np.sqrt(np.mean(shapely.area(g)))
    return {(int(a), int(b)) for a, b, l in zip(i, j, L) if l > 1e-4 * scale}


def holes(geoms):
    """Interior rings of the union (gaps enclosed by land), as (count, total area)."""
    u = shapely.union_all(np.asarray(geoms, dtype=object), grid_size=None)
    rings = [r for p in shapely.get_parts(u) for r in p.interiors]
    return len(rings), float(sum(shapely.Polygon(r).area for r in rings))


def metrics(case, geoms, flow):
    c = CASES[case]
    g = np.asarray(geoms, dtype=object)
    A = shapely.area(g)
    v = np.asarray(c["values"], float)
    T = v / v.sum() * A.sum()
    ipq = 4 * np.pi * A / shapely.length(g) ** 2
    union = shapely.union_all(g)
    fa, ga = adjacency(flow), adjacency(geoms)
    lab = c["labels"]
    nh, ha = holes(geoms)
    nh0, _ = holes(flow)
    mind = []  # smallest water gap between parts that touch no other part (islands)
    return dict(
        ipq_mean=float(ipq.mean()), ipq_min=float(ipq.min()), ipq_min_name=lab[int(np.argmin(ipq))],
        area_err_max=float(np.abs(A / T - 1).max()), valid=bool(shapely.is_valid(g).all()),
        overlap_frac=float((A.sum() - union.area) / A.sum()), holes=nh - nh0, hole_area_frac=ha / A.sum(),
        lost=sorted(f"{lab[a]}-{lab[b]}" for a, b in fa - ga), gained=sorted(f"{lab[a]}-{lab[b]}" for a, b in ga - fa),
        parts=int(sum(len(shapely.get_parts(x)) for x in g)), parts_flow=int(sum(len(shapely.get_parts(x)) for x in flow)),
    )


def main(cases, variants):
    for case in cases:
        flow = geoms_of(case, "flow")
        vals = CASES[case]["values"]
        for vn in variants:
            if vn == "v1":
                geoms, st = geoms_of(case, "v1"), dict(seconds=float("nan"))
            elif vn == "flow":
                geoms, st = flow, dict(seconds=float("nan"))
            else:
                kw = dict(BASE, **VARIANTS[vn])
                t0 = time.perf_counter()
                geoms, st = st2.run(flow, vals, **kw)
                print(case, vn, f"{time.perf_counter() - t0:.1f}s", st["rounds"], "rounds", st["iterations"], "it",
                      {k: round(v, 1) for k, v in st["timers"].items()}, flush=True)
            m = metrics(case, geoms, flow)
            rec = dict(case=case, variant=vn, seconds=st["seconds"], rounds=st.get("rounds"), iterations=st.get("iterations"),
                       n_events=len(st.get("events", [])), **m)
            print(json.dumps(rec), flush=True)
            with open(DATA / "metrics.jsonl", "a") as f:
                f.write(json.dumps(rec) + "\n")
            (DATA / f"res_{case}_{vn}.pkl").write_bytes(pickle.dumps(dict(geoms=[shapely.to_wkb(x) for x in geoms],
                                                                          stats={k: v for k, v in st.items() if k != "energy"})))


if __name__ == "__main__":
    main(sys.argv[1].split(","), sys.argv[2].split(","))
