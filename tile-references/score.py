"""Measures and the two objectives of the earlier prototypes, applied to hand and algorithm layouts."""
import pickle
import numpy as np
import common as K
import study2 as S
import common_ref as C


def terms_b(c, T, cost):
    """Objective of variant (b): assignment cost plus contact, far-contact and coast terms, term by term."""
    mp, inp = c.mp, c.inp
    A = mp.A[np.ix_(T, T)]
    bridges = {tuple(sorted(map(int, p))) for p in mp.bridges}
    t = dict(position=float(((inp.p - mp.cen[T]) ** 2).sum() / mp.step**2))
    t["land shape"] = float(cost[np.arange(inp.n), T].sum() - t["position"])
    border = 0.0
    for (a, b), s in zip(inp.pairs, inp.sal):
        ok = A[a, b] and np.dot(mp.cen[T[b]] - mp.cen[T[a]], inp.p[b] - inp.p[a]) > 0
        if not ok:
            border += S.BRIDGE if (min(a, b), max(a, b)) in bridges else S.BETA * (1 + 3 * min(s / 0.25, 1))
    t["lost borders"] = border
    land = inp.part[:, None] != inp.part[None, :]
    new = np.triu(A & ~inp.W, 1)
    t["false contacts"] = float(S.GAMMA_LAND * (new & land).sum() + S.GAMMA * (new & ~land & (inp.hop >= 3)).sum())
    used = np.zeros(len(mp.cen), bool); used[T] = True
    coast = 0.0
    for r in np.flatnonzero(inp.share >= S.COAST_MIN):
        nbc = np.asarray(mp.nb[T[r]]); d = mp.cen[nbc] - mp.cen[T[r]]
        cos = d @ inp.cdir[r] / np.linalg.norm(d, axis=1)
        if used[nbc[cos.argmax()]]:
            coast += S.KAPPA * inp.share[r]
    t["coast"] = coast
    return t


def terms_r(c, T):
    """Objective of the rule search (round 2): 100 x rule violation + contact energy."""
    mp = c.mp
    graded = mp.violations(T)[1]
    disp = 0.5 * np.linalg.norm(mp.cen[T] - mp.tg, axis=1).sum() / mp.step
    h = mp.H[T[mp.P[:, 0]], T[mp.P[:, 1]]]
    gap = 0.5 * np.minimum((h - 1) ** 2, 9).sum()
    false = 0.5 * np.triu(mp.A[np.ix_(T, T)] & ~mp.W, 1).sum()
    used = np.zeros(len(mp.cen), bool); used[T] = True
    pockets = ((mp.A[:, used].sum(1) >= mp.k_pocket) & ~used).sum()
    return {"rules x100": 100 * graded, "position": disp, "lost borders": gap, "false contacts": false, "pockets": float(pockets)}


def best_shift(c, k, fun, R=5):
    best = None
    for dq in range(-R, R + 1):
        for dr in range(-R, R + 1):
            T = c.shifted(k, dq, dr)
            if T is None:
                continue
            t = fun(T); s = sum(t.values())
            if best is None or s < best[0]:
                best = (s, t, (dq, dr), T)
    return best


def descriptive(c, T):
    mp, inp = c.mp, c.inp
    m = S.measures2(mp, T, inp)
    A = mp.A[np.ix_(T, T)]
    new = np.triu(A & ~inp.W, 1)
    p, q = inp.p - inp.p.mean(0), mp.cen[T] - mp.cen[T].mean(0)
    s = (p * q).sum() / (p * p).sum()
    res = np.linalg.norm(s * p - q, axis=1) / mp.step
    m.update(touch=float((A & inp.W).sum() / inp.W.sum()), false=int(new.sum()),
             lost=int((inp.W.sum() - (A & inp.W).sum()) // 2), scale=float(s), resid=float(res.mean()), resid_max=float(res.max()),
             pieces_extra=mp.violations(T)[0][1], foreign=mp.violations(T)[0][2], opposite=mp.violations(T)[0][3], bridge=mp.violations(T)[0][0])
    return m


if __name__ == "__main__":
    rs = C.refs()
    allout = {}
    for name in dict.fromkeys(r["scenario"] for r in rs):
        c = C.Case(name, [r for r in rs if r["scenario"] == name])
        K_ = c.mp
        cost = S.costs(c.mp, c.tr, c.inp, c.inp.p, c.inp.geoms)
        T0 = np.empty(c.inp.n, int); from scipy.optimize import linear_sum_assignment as L; r_, c_ = L(cost); T0[r_] = c_
        out = {}
        for k in c.L:
            sb = best_shift(c, k, lambda T: terms_b(c, T, cost))
            sr = best_shift(c, k, lambda T: terms_r(c, T))
            d = descriptive(c, c.L[k])
            h = c.mp.H[T0, sb[3]]
            out[k] = dict(b=sb[:3], r=sr[:3], d=d, T=c.L[k], within1=float((h <= 1).mean()), within2=float((h <= 2).mean()), hmax=int(h.max()))
            print(f"{name:10s} {k:7s} Eb {sb[0]:7.1f} {{{', '.join(f'{a[:6]} {v:.0f}' for a, v in sb[1].items())}}} shift {sb[2]} | "
                  f"Er {sr[0]:7.1f} {{{', '.join(f'{a[:6]} {v:.0f}' for a, v in sr[1].items())}}}", flush=True)
            print(f"{'':18s} touch {d['touch']:.2f} lost {d['lost']} false {d['false']} far {d['far']} rules {d['rules']} holes {d['enclosed']} boxed {d['boxed']} side {d['side_lost']} tips {d['tip_lost']}/{d['n_tips']} order {d['order']:.0f} resid {d['resid']:.2f}/{d['resid_max']:.1f} scale {d['scale']:.2f} reach1 {out[k]['within1']:.2f} reach2 {out[k]['within2']:.2f} hmax {out[k]['hmax']}", flush=True)
        refk = [k for k in c.L if k.startswith("ref")]
        for k in refk:
            moved = (np.any(c.cells[k] != c.cells["round2"], axis=1)).mean()
            print(f"{name}: {k} regions not on their round-2 tile: {moved:.2f}", flush=True)
        if len(refk) == 2:
            a, b = (c.L[k] for k in refk)
            Aa, Ab = np.triu(c.mp.A[np.ix_(a, a)], 1), np.triu(c.mp.A[np.ix_(b, b)], 1)
            best = max((np.mean(np.all(c.cells[refk[0]] + [i, j] == c.cells[refk[1]], axis=1)) for i in range(-5, 6) for j in range(-5, 6)))
            h = c.mp.H[a, b]
            print(f"{name}: two refs: same tile {best:.2f}, within one tile {np.mean(h <= 1):.2f}, contact overlap {(Aa & Ab).sum() / (Aa | Ab).sum():.2f}", flush=True)
        allout[name] = out
    pickle.dump(allout, open(C.HERE / "scores.pkl", "wb"))
