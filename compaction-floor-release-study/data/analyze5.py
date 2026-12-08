"""Metrics and tables of study 5 (release x q). Helpers from study 4's analyze.py (same lost-pair definition as
lib2.metrics: input pair in contact, output pair not; contact = shared boundary longer than 0.002 sqrt(mean area)).

usage: python analyze5.py          writes data/metrics5.pkl and data/tables.txt
"""

import glob
import itertools
import os
import pickle

import numpy as np
import shapely

import analyze as A

H = os.path.dirname(os.path.abspath(__file__))
RELS_SA = [0.02, 0.05, 0.08, 0.12, 0.2]
RELS_SMALL = [0.05, 0.12, 0.2]
QS_SA = [0.0, 0.25, 0.5, 0.75, 1.0]
QS_SMALL = [0.0, 0.5, 1.0]
SETTINGS = {"sa": [(1.0, 0.0), (1.0, 3.0), (0.6, 30.0)], "us": [(1.0, 0.0)], "eu": [(1.0, 0.0)]}
VARIANTS = {"sa": [("lin", 1.0), ("lin", 2.0), ("quad", 8.0), ("quad", 32.0)], "us": [("lin", 1.0), ("quad", 32.0)],
            "eu": [("lin", 1.0), ("quad", 32.0)]}
BR = 4


def load(case):
    runs = {}
    for p in glob.glob(f"{H}/data/runs/{case}_*.pkl"):
        r = pickle.load(open(p, "rb"))
        runs[r["job"]] = r
    return runs


def metrics(r, info, pl0):
    g0, a0, f0, tol, names = info
    q = r["job"][5]
    g = shapely.from_wkb(r["wkb"])
    f, cl = A.coast_share(g)
    floor = q * f0 * 2 * np.sqrt(np.pi * a0)
    per, area = shapely.length(g), shapely.area(g)
    below = [i for i in range(len(g)) if floor[i] > 0 and cl[i] < 0.95 * floor[i]]
    pl = set(A.pair_lengths(g, tol))
    return dict(
        g=g, f=f, below=below, pl=pl, lost=frozenset(pl0 - pl), gained=frozenset(pl - pl0),
        comp=float(np.mean(4 * np.pi * area / per**2)), err=float(np.max(np.abs(area / a0 - 1))),
        valid=bool(np.all(shapely.is_valid(g))), holes=A.holes(g), time=r["time"], stats=r["stats"],
    )


def cell(M, case, s, cw, mode, w, q, rel):
    if q == 0:
        return M.get((case, s, cw, "none", 0.0, 0.0, rel))
    return M.get((case, s, cw, mode, w, q, rel))


def nm(names, pair, ref=None):
    a, b = pair
    if ref is not None:
        return names[b if a == ref else a][:4]
    return f"{names[a][:4]}-{names[b][:4]}"


def main():
    out = []

    def P(*x):
        out.append(" ".join(str(v) for v in x))

    allm = {}
    summary = {}
    for case in ("sa", "us", "eu"):
        info = A.start(case)
        g0, a0, f0, tol, names = info
        pl0 = set(A.pair_lengths(g0, tol))
        runs = load(case)
        M = {}
        for k, r in runs.items():
            if "error" in r:
                P("ERROR", k, r["error"])
                continue
            M[k] = metrics(r, info, pl0)
        rels = RELS_SA if case == "sa" else RELS_SMALL
        qs = QS_SA if case == "sa" else QS_SMALL
        P(f"\n######## {case}: {len(names)} regions, {len(pl0)} input pairs, {len(M)} runs")
        for s, cw in SETTINGS[case]:
            P(f"\n==== {case} strength {s:g} coast_weight {cw:g}")
            nones = {rel: cell(M, case, s, cw, "none", 0, 0, rel) for rel in rels}
            P("none (q = 0) by release: lost count / gained / Brazil lost / comp / holes / t")
            for rel in rels:
                m = nones[rel]
                br = ",".join(sorted(nm(names, p, BR) for p in m["lost"] if BR in p)) if case == "sa" else ""
                P(f"  rel {rel:<5g} lost {len(m['lost']):2d} gained {len(m['gained']):2d}  {br:24s} comp {m['comp']:.3f} "
                  f"holes {m['holes']} t {m['time']:.1f}  lost: {sorted(nm(names, p) for p in m['lost'])}")
            for mode, w in VARIANTS[case]:
                lab = f"{mode} {w:g}"
                C = {(rel, q): cell(M, case, s, cw, mode, w, q, rel) for rel in rels for q in qs}
                P(f"\n-- {lab}: total lost pairs (rows release, columns q)")
                P("rel\\q " + " ".join(f"{q:>5g}" for q in qs))
                for rel in rels:
                    P(f"{rel:<5g} " + " ".join(f"{len(C[rel, q]['lost']):5d}" for q in qs))
                if case == "sa":
                    P(f"-- {lab}: Brazil's lost pairs (Brazil coast share)")
                    for rel in rels:
                        row = []
                        for q in qs:
                            m = C[rel, q]
                            b = ",".join(sorted(nm(names, p, BR) for p in m["lost"] if BR in p)) or "-"
                            row.append(f"{b} ({m['f'][BR]:.2f})")
                        P(f"{rel:<5g} " + " | ".join(f"{x:22s}" for x in row))
                # other metrics
                P(f"-- {lab}: #below 0.95 floor / comp / max area err / valid / holes / time")
                for rel in rels:
                    P(f"{rel:<5g} " + " | ".join(
                        f"{len(C[rel, q]['below'])} {C[rel, q]['comp']:.3f} {C[rel, q]['err']:.0e} "
                        f"{'y' if C[rel, q]['valid'] else 'N'} {C[rel, q]['holes']} {C[rel, q]['time']:.1f}"
                        for q in qs))
                # (d) redundancy: q > 0 cells whose lost set equals that of a none run
                none_sets = {rel: nones[rel]["lost"] for rel in rels}
                cells = [(rel, q) for rel in rels for q in qs if q > 0]
                eq_same = sum(C[c]["lost"] == none_sets[c[0]] for c in cells)
                eq_any = sum(any(C[c]["lost"] == v for v in none_sets.values()) for c in cells)
                # count explained by release or q: R^2 of linear fits on (index of release, q)
                X = np.array([(rels.index(rel), q) for rel in rels for q in qs], float)
                y = np.array([len(C[rel, q]["lost"]) for rel in rels for q in qs], float)

                def r2(cols):
                    Z = np.column_stack([np.ones(len(y))] + [X[:, c] for c in cols])
                    beta, *_ = np.linalg.lstsq(Z, y, rcond=None)
                    res = y - Z @ beta
                    tot = ((y - y.mean()) ** 2).sum()
                    return (1 - (res**2).sum() / tot) if tot > 0 else float("nan"), beta

                r2r, br_ = r2([0])
                r2q, bq_ = r2([1])
                r2b, bb_ = r2([0, 1])
                # q effect beyond release: pairs lost in a q > 0 cell but in no none run at any release
                novel = set()
                for c in cells:
                    novel |= C[c]["lost"] - set().union(*none_sets.values())
                novel_br = sorted(nm(names, p) for p in novel if BR in p) if case == "sa" else []
                # (c) smoothness along release (fixed q) and along q (fixed release)
                def steps(seq):
                    fl, ious, mins, nonnest = [], [], [], 0
                    for m1, m2 in zip(seq, seq[1:]):
                        fl.append(len(m1["pl"] ^ m2["pl"]))
                        mi, mn = A.iou(m1["g"], m2["g"], a0)
                        ious.append(mi)
                        mins.append(mn)
                        nonnest += not (m1["lost"] <= m2["lost"])
                    return fl, ious, mins, nonnest

                along_r = [steps([C[rel, q] for rel in rels]) for q in qs]
                along_q = [steps([C[rel, q] for q in qs]) for rel in rels]

                def agg(lst):
                    fl = [x for a in lst for x in a[0]]
                    io = [x for a in lst for x in a[1]]
                    mn = [x for a in lst for x in a[2]]
                    nn = sum(a[3] for a in lst)
                    return dict(flips=sum(fl), flips_mean=np.mean(fl), iou=np.mean(io), iou_min=np.min(mn),
                                nonnest=nn, steps=len(fl))

                sr, sq = agg(along_r), agg(along_q)
                sr0 = agg(along_r[:1])  # release steps at q = 0 (no floor)
                summary[(case, s, cw, mode, w)] = dict(eq_same=eq_same, eq_any=eq_any, n=len(cells), r2r=r2r, r2q=r2q,
                                                       r2b=r2b, beta=bb_, novel=sorted(nm(names, p) for p in novel),
                                                       novel_br=novel_br, along_r=sr, along_q=sq, along_r_q0=sr0)
                P(f"-- {lab}: redundancy: q>0 cells with lost set == none at same release {eq_same}/{len(cells)}, "
                  f"== none at some release {eq_any}/{len(cells)}; R2 count~release {r2r:.2f}, ~q {r2q:.2f}, "
                  f"~both {r2b:.2f} (slopes per release step {bb_[1]:.2f}, per unit q {bb_[2]:.2f}); "
                  f"pairs lost only with a floor: {sorted(nm(names, p) for p in novel)}")
                P(f"-- {lab}: smoothness along release (fixed q): flips {sr['flips']} over {sr['steps']} steps, "
                  f"IoU mean {sr['iou']:.3f} min {sr['iou_min']:.2f}, non-nested {sr['nonnest']}; "
                  f"along q (fixed release): flips {sq['flips']} over {sq['steps']} steps, IoU mean {sq['iou']:.3f} "
                  f"min {sq['iou_min']:.2f}, non-nested {sq['nonnest']}")
                P("   flips per release step at each q: " + "; ".join(
                    f"q{q:g}: {a[0]}" for q, a in zip(qs, along_r)))
                P("   flips per q step at each release: " + "; ".join(
                    f"r{rel:g}: {a[0]}" for rel, a in zip(rels, along_q)))
        for k, m in M.items():
            m = dict(m)
            m.pop("g")
            allm[k] = m
    pickle.dump(dict(metrics=allm, summary=summary), open(f"{H}/data/metrics5.pkl", "wb"))
    open(f"{H}/data/tables.txt", "w").write("\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    main()
