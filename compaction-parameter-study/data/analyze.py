import pickle, sys
import numpy as np, shapely
from scipy.stats import spearmanr
import lib
from sweep import K, S, C, T, nk, ns, nc, nt

R = pickle.load(open(lib.H + "/res_sa_us_eu.pkl", "rb"))
names = {c: list(lib.data()[c].get("name", lib.data()[c].get("State Abbreviation")).values) for c in ("sa", "us", "eu")}

def get(case, tag, **kw):
    key = (case, tag, tuple(sorted(kw.items())))
    m, w = R[key][0]
    return m, (shapely.from_wkb(w) if w is not None else None)

def seq(case, tag, vals, par, extra=None, ntag=None, nfun=None):
    out = []
    for v in vals:
        kw = dict(extra or {}); kw[par] = v
        out.append(get(case, tag, **kw))
    return out

def monot(case, runs):
    """fraction of start pairs (and of pairs present in any run) with border length monotone nonincreasing in the param
    direction (given order of runs = increasing 'release' direction)."""
    g0, tol, pl0 = lib.start_info(case)
    pairs = list(pl0)
    mon = 0; flips = 0
    for p in pairs:
        L = [r[0]["pl"].get(p, 0.0) for r in runs]
        if all(L[i + 1] <= L[i] + 1e-9 * max(L) + 0.02 * tol for i in range(len(L) - 1)): mon += 1
    return mon / len(pairs)

def sweep_report(case, tag, vals, par, extra, ntag, nfun, order_desc):
    """order_desc: reorder vals so that the expected 'more release' direction comes first->last"""
    vs = list(vals)
    if order_desc: vs = vs[::-1]
    runs = seq(case, tag, vs, par, extra)
    nruns = [get(case, ntag, **{**(extra or {}), par: nfun(v)}) for v in vs]
    base = lib.start_info(case)[2]
    tb = [r[0]["borders"] for r in runs]
    rho = spearmanr(range(len(vs)), tb)[0]
    mono = monot(case, runs)
    # pairs present at each run
    nump = [r[0]["npairs"] for r in runs]
    # chaos: neighbor
    iou_m, iou_min, hd_m, hd_max, flipn = [], [], [], [], []
    for r, n in zip(runs, nruns):
        a, b = r[1], n[1]
        i1, i2, h1, h2 = lib.compare(case, a, b)
        iou_m.append(i1); iou_min.append(i2); hd_m.append(h1); hd_max.append(h2)
        sa = set(r[0]["pl"]); sb = set(n[0]["pl"])
        flipn.append(len(sa ^ sb))
    return dict(vals=vs, runs=runs, nruns=nruns, rho=rho, mono=mono, nump=nump, borders=tb,
                iou_m=iou_m, iou_min=iou_min, hd_m=hd_m, hd_max=hd_max, flips=flipn)

if __name__ == "__main__":
    for case in ("sa", "us", "eu"):
        g0, tol, pl0 = lib.start_info(case)
        print(f"\n===== {case}: start pairs {len(pl0)}, borders {sum(pl0.values())/1e3:.0f} km")
        # determinism
        for k in (1.0, 0.5):
            kw = {} if k == 1.0 else {"stickiness": k}
            (m1, w1), (m2, w2) = get(case, "det", **kw), get(case, "det2", **kw)
            same = np.array_equal(shapely.to_wkb(w1), shapely.to_wkb(w2))
            dm = max(shapely.hausdorff_distance(w1, w2)) if not same else 0
            print(f"determinism k={k}: identical={same} maxHaus={dm:.3g}")
        specs = [
            ("stk new cut", "stk", K, "stickiness", {"old": False, "cut": True}, "stk_n", nk, True),
            ("stk new nocut", "stk", K, "stickiness", {"old": False, "cut": False}, "stk_n", nk, True),
            ("stk old cut", "stk", K, "stickiness", {"old": True, "cut": True}, "stk_n", nk, True),
            ("stk old nocut", "stk", K, "stickiness", {"old": True, "cut": False}, "stk_n", nk, True),
            ("strength (desc=less)", "str", S, "strength", {}, "str_n", ns, False),
            ("coast_weight (desc)", "cw", C, "coast_weight", {}, "cw_n", nc, True),
            ("target a", "tgt", T, "tgt", {}, "tgt_n", nt, False),
        ]
        for name, tag, vals, par, extra, ntag, nfun, desc in specs:
            r = sweep_report(case, tag, vals, par, extra, ntag, nfun, desc)
            print(f"-- {name}: vals {r['vals']}")
            print("   borders km", [round(b / 1e3) for b in r["borders"]], "rho(borders)=%.2f" % r["rho"], "pair-mono=%.2f" % r["mono"])
            print("   coast km  ", [round(x[0]["coast"] / 1e3) for x in r["runs"]])
            print("   comp      ", [round(x[0]["comp"], 3) for x in r["runs"]])
            print("   disp      ", [round(x[0]["disp"], 3) for x in r["runs"]])
            print("   err       ", [float("%.1e" % x[0]["err"]) for x in r["runs"]])
            print("   ovl/holes ", [(float("%.0e" % x[0]["overlap"]), x[0]["holes"]) for x in r["runs"]])
            print("   lost/gain ", [(x[0]["lost"], x[0]["gained"]) for x in r["runs"]])
            print("   time      ", [round(x[0]["time"], 1) for x in r["runs"]])
            print("   nbr IoUmean", [round(x, 3) for x in r["iou_m"]], "min", [round(x, 3) for x in r["iou_min"]])
            print("   nbr Haus mean/max", [round(x, 3) for x in r["hd_m"]], [round(x, 3) for x in r["hd_max"]])
            print("   nbr pair flips", r["flips"])
