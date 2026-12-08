"""Predictability metrics of the sweeps (data/sweep_METHOD_CASE.pkl) -> data/table.pkl and a text report.

Per method, case and parameter (runs ordered in the direction of more compaction / release: stickiness 1 -> 0,
strength low -> high, coast_weight high -> low, release low -> high):
- rho_B: Spearman correlation of total border length with the position in that order (-1: always falling).
- mono5: share of start pairs whose border length never rises by more than 5 % (+ a small tolerance) along the order.
- returns: pairs that vanish at one value and are back at a later value (topology not monotone).
- flips: pair-set differences between a run and its neighbor run (+2 %), mean and max over the values.
- IoU: mean over values of the mean per-region IoU with the neighbor run; min over values of the worst region.
- jump: median over vanishing events of the border length at the last value before it vanished, in units of the
  square root of the smaller target area (small: links thin out before they go).
"""

import os
import pickle
import sys

import numpy as np
import shapely
from scipy.stats import spearmanr

import lib2
import sweep2

ORDER = {"stickiness": True, "strength": False, "coast_weight": True, "release": False}  # True: reverse the values


def load(method, case):
    p = f"{lib2.H}/data/sweep_{method}_{case}.pkl"
    return pickle.load(open(p, "rb")) if os.path.exists(p) else None


def geoms(entry):
    return None if entry[1] is None else shapely.from_wkb(entry[1])


def sweep_metrics(R, method, case, par):
    vals, nf = sweep2.SWEEPS[par]
    vs = list(vals)[::-1] if ORDER[par] else list(vals)
    runs = [R.get(("sweep", par, v)) for v in vs]
    nbs = [R.get(("neighbor", par, nf(v))) for v in vs]
    ok = [r is not None and "error" not in r[0] for r in runs]
    if not all(ok):
        return dict(error=sum(not o for o in ok))
    g0, tol, pl0 = lib2.start_info(case)
    A = shapely.area(g0)
    B = [r[0]["borders"] for r in runs]
    Cc = [r[0]["coast"] for r in runs]
    rho = spearmanr(range(len(vs)), B)[0]
    rhoC = spearmanr(range(len(vs)), Cc)[0]
    mono = 0
    for p in pl0:
        L = [r[0]["pl"].get(p, 0.0) for r in runs]
        if all(L[i + 1] <= 1.05 * L[i] + tol for i in range(len(L) - 1)):
            mono += 1
    allpairs = set().union(*[set(r[0]["pl"]) for r in runs]) | set(pl0)
    returns = 0
    jumps = []
    for p in allpairs:
        present = [p in r[0]["pl"] for r in runs]
        # vanish then return
        seen_gone = False
        for k in range(1, len(present)):
            if present[k - 1] and not present[k]:
                seen_gone = True
                L = runs[k - 1][0]["pl"][p]
                jumps.append(L / np.sqrt(min(A[p[0]], A[p[1]])))
            if seen_gone and present[k] and not present[k - 1]:
                returns += 1
                break
    flips, iou_m, iou_min = [], [], []
    for r, nb in zip(runs, nbs):
        if nb is None or "error" in nb[0]:
            continue
        flips.append(len(set(r[0]["pl"]) ^ set(nb[0]["pl"])))
        a, b, _, _ = lib2.compare(case, geoms(r), geoms(nb))
        iou_m.append(a)
        iou_min.append(b)
    lost = [r[0]["lost"] for r in runs]
    gained = [r[0]["gained"] for r in runs]
    return dict(
        vals=vs, rho_B=rho, rho_C=rhoC, mono5=mono / len(pl0), returns=returns, flips_mean=float(np.mean(flips)),
        flips_max=int(np.max(flips)), iou_mean=float(np.mean(iou_m)), iou_min=float(np.min(iou_min)),
        jump=float(np.median(jumps)) if jumps else np.nan, njumps=len(jumps), flips=flips, iou_list=iou_min, lost=lost, gained=gained, borders=B,
        coast=Cc, comp=[r[0]["comp"] for r in runs], int_dev=[r[0].get("int_dev", np.nan) for r in runs],
        time=[r[0]["time"] for r in runs],
    )


def quality(R):
    """Defects over all runs of a method and case."""
    ms = [m for (m, w) in R.values() if "error" not in m]
    err = [m for (m, w) in R.values() if "error" in m]
    return dict(
        runs=len(R), errors=len(err), timeouts=sum(m.get("error") == "timeout" for m in err),
        err_max=max(m["err"] for m in ms), overlap_max=max(m["overlap"] for m in ms),
        holes=sum(m["holes"] > 0 for m in ms), invalid=sum(not m["valid"] for m in ms),
        time_median=float(np.median([m["time"] for m in ms])), time_max=float(np.max([m["time"] for m in ms])),
    )


def determinism(R):
    out = []
    for k in (1.0, 0.5):
        a, b = R.get(("repeat", "stickiness", k)), R.get(("repeat2", "stickiness", k))
        if a and b and a[1] is not None and b[1] is not None:
            out.append(bool(np.array_equal(a[1], b[1])))
    return all(out) if out else None


if __name__ == "__main__":
    methods = sys.argv[1:] or ["cur", "Z", "Z1", "ZB", "M"]
    table = {}
    lines = []
    for method in methods:
        for case in ("sa", "us", "eu", "af"):
            R = load(method, case)
            if R is None:
                continue
            q = quality(R)
            det = determinism(R)
            d = R.get(("sweep", "stickiness", 1.0))
            dm = d[0] if d else {}
            table[(method, case, "quality")] = dict(q, det=det, default=dm)
            lines.append(f"\n== {method} {case}: {q} deterministic={det}")
            if dm and "error" not in dm:
                lines.append(
                    f"   default: B {dm['borders']/1e3:.0f}k C {dm['coast']/1e3:.0f}k comp {dm['comp']:.3f} "
                    f"disp {dm['disp']:.3f} lost {dm['lost']} gained {dm['gained']} int_dev {dm.get('int_dev', 0):.1f} "
                    f"err {dm['err']:.1e} t {dm['time']:.1f}")
            for par in sweep2.method_params(method):
                s = sweep_metrics(R, method, case, par)
                table[(method, case, par)] = s
                if "error" in s:
                    lines.append(f"   {par}: {s['error']} runs failed")
                    continue
                lines.append(
                    f"   {par:12s} rho_B {s['rho_B']:+.2f} rho_C {s['rho_C']:+.2f} mono5 {s['mono5']:.2f} "
                    f"returns {s['returns']} flips {s['flips_mean']:.1f}/{s['flips_max']} IoU {s['iou_mean']:.3f}/"
                    f"{s['iou_min']:.2f} jump {s['jump']:.3f} (n {s['njumps']}) lost {s['lost']} gained {s['gained']}")
                lines.append(f"   {'':12s} flips {s['flips']} worst IoU {np.round(s['iou_list'], 2).tolist()}")
                lines.append(f"   {'':12s} comp {np.round(s['comp'], 3).tolist()} int_dev "
                             f"{np.round(s['int_dev'], 1).tolist()}")
    txt = "\n".join(lines)
    print(txt)
    tag = "_".join(methods)
    open(f"{lib2.H}/data/analysis_{tag}.txt", "w").write(txt)
    pickle.dump(table, open(f"{lib2.H}/data/table_{tag}.pkl", "wb"))
