"""Metrics of the floor runs (helpers adapted from study3/lib2.py and brazil.py).

usage: python analyze.py [CASE ...]   writes data/metrics.pkl and prints tables.
"""

import glob
import os
import pickle
import sys

import numpy as np
import shapely

H = os.path.dirname(os.path.abspath(__file__))
DATA = "/home/fakl/carto-flow/.claude/worktrees/agent-a78b8d8a48017a7dd/study3/data/data.pkl"
D = pickle.load(open(DATA, "rb"))
NAMECOL = {"sa": "name", "us": "State Abbreviation", "eu": "name"}


def coast_share(g):
    outline = shapely.union_all(g).boundary
    cl = shapely.length(shapely.intersection(shapely.boundary(g), outline))
    return cl / shapely.length(g), cl


def pair_lengths(g, tol):
    b = shapely.boundary(g)
    i, j = shapely.STRtree(b).query(b, predicate="intersects")
    m = i < j
    out = {}
    for a, c in zip(i[m], j[m]):
        L = shapely.length(shapely.intersection(b[a], b[c]))
        if L > tol:
            out[(int(a), int(c))] = float(L)
    return out


def holes(g):
    return sum(len(p.interiors) for p in shapely.get_parts(shapely.union_all(g)))


def iou(ga, gb, a0):
    v = shapely.area(shapely.intersection(ga, gb)) / shapely.area(shapely.union(ga, gb))
    big = a0 >= 0.01 * a0.mean()
    return float(v.mean()), float(v[big].min())


def start(case):
    g0 = np.asarray(shapely.force_2d(np.asarray(D[case].geometry.values, dtype=object)), dtype=object)
    a0 = shapely.area(g0)
    f0, _ = coast_share(g0)
    tol = 0.002 * np.sqrt(a0.mean())
    return g0, a0, f0, tol, list(D[case][NAMECOL[case]].values)


def load(case):
    runs = {}
    for p in glob.glob(f"{H}/data/runs/{case}_*.pkl"):
        r = pickle.load(open(p, "rb"))
        runs[r["job"]] = r
    return runs


def metrics(case, r, info):
    g0, a0, f0, tol, _ = info
    q = r["job"][5]
    g = shapely.from_wkb(r["wkb"])
    f, cl = coast_share(g)
    floor = q * f0 * 2 * np.sqrt(np.pi * a0)
    per = shapely.length(g)
    area = shapely.area(g)
    below = [i for i in range(len(g)) if floor[i] > 0 and cl[i] < 0.95 * floor[i]]
    return dict(
        g=g, f=f, cl=cl, floor=floor, below=below, pl=pair_lengths(g, tol),
        comp=float(np.mean(4 * np.pi * area / per**2)), err=float(np.max(np.abs(area / a0 - 1))),
        valid=bool(np.all(shapely.is_valid(g))), holes=holes(g), time=r["time"], stats=r["stats"],
    )


def setting_table(case, s, cw, runs, info, ref=4):
    g0, a0, f0, tol, names = info
    none = runs.get((case, s, cw, "none", 0.0, 0.0))
    if none is None:
        return {}
    m0 = metrics(case, none, info)
    variants = sorted({(k[3], k[4]) for k in runs if k[:3] == (case, s, cw) and k[3] != "none"},
                      key=lambda v: (["barrier", "discount", "quad", "lin", "combo"].index(v[0]), v[1]))
    out = {("none", 0.0, 0.0): m0}
    print(f"\n=== {case} strength {s:g} coast_weight {cw:g}   (q=0: comp {m0['comp']:.3f}, holes {m0['holes']}, "
          f"t {m0['time']:.1f}s, {names[ref]} share {m0['f'][ref]:.3f}, input {f0[ref]:.3f})")
    print(f"{'variant':14s} {'q':>4s} {names[ref][:6]:>6s} {'#below':>6s} {'worst C/F':>9s} {'lost vs q0 (ref)':>24s} "
          f"{'flips':>5s} {'IoU mean/min':>12s} {'comp':>6s} {'err':>7s} {'val':>3s} {'holes':>5s} {'t':>5s} "
          f"{'rel':>3s} fin")
    for mode, w in variants:
        prev = m0
        for q in sorted(k[5] for k in runs if k[:5] == (case, s, cw, mode, w)):
            r = runs[(case, s, cw, mode, w, q)]
            if "error" in r:
                print(mode, w, q, r["error"])
                continue
            m = metrics(case, r, info)
            out[(mode, w, q)] = m
            lost_ref = [names[b if a == ref else a][:4] for a, b in set(m0["pl"]) - set(m["pl"]) if ref in (a, b)]
            gained_ref = [names[b if a == ref else a][:4] for a, b in set(m["pl"]) - set(m0["pl"]) if ref in (a, b)]
            flips = len(set(m["pl"]) ^ set(prev["pl"]))
            mi, mn = iou(m["g"], prev["g"], a0)
            m.update(flips=flips, iou=(mi, mn), lost_ref=lost_ref, gained_ref=gained_ref)
            ratio = np.min(m["cl"][m["floor"] > 0] / m["floor"][m["floor"] > 0])
            lr = ("-" + ",".join(lost_ref) if lost_ref else "") + ("+" + ",".join(gained_ref) if gained_ref else "")
            print(f"{mode + ' ' + format(w, 'g'):14s} {q:4.1f} {m['f'][ref]:6.3f} {len(m['below']):6d} {ratio:9.2f} "
                  f"{lr:>24s} {flips:5d} {mi:6.3f}/{mn:5.2f} {m['comp']:6.3f} {m['err']:7.0e} "
                  f"{'y' if m['valid'] else 'N':>3s} {m['holes']:5d} {m['time']:5.1f} {len(m['stats']['releases']):3d} "
                  f"{'y' if m['stats']['finished'] else 'n'}")
            prev = m
    return out


if __name__ == "__main__":
    cases = sys.argv[1:] or ["sa", "us", "eu"]
    allm = {}
    for case in cases:
        info = start(case)
        runs = load(case)
        ref = 4 if case == "sa" else 0
        if case != "sa":
            ref = int(np.argmax(info[2] * 0 + [n in ("NV", "Germany") for n in info[4]]))
        for s, cw in sorted({k[1:3] for k in runs}):
            t = setting_table(case, s, cw, runs, info, ref)
            for k, m in t.items():
                m.pop("g")
                allm[(case, s, cw) + k] = m
    path = f"{H}/data/metrics_{'_'.join(cases)}.pkl"
    pickle.dump(allm, open(path, "wb"))
