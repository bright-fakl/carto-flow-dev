"""Figures of the study (PNG, 150 dpi; every map panel of a case has the same extent and scale).

usage: python figs2.py sweeps METHOD [METHOD ...]   one figure per method and parameter, equal-area South America
       python figs2.py pairs CUR REC               per-pair border length against stickiness, two methods
       python figs2.py soap                        soap-bubble check (runs it, data/soap.pkl)
"""

import os
import pickle
import sys

import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import draw  # noqa: E402
import lib2  # noqa: E402
import sweep2  # noqa: E402
from analyze2 import load  # noqa: E402

OUT = lib2.H + "/figs"
LABEL = {"cur": "current", "Z": "Z (continuous release)", "Z1": "Z1 (single pass)", "ZB": "ZB (release ~ sqrt cost)",
         "ZS": "ZS (Z, converged descent)", "ZC": "ZC (Z with continuation)", "M": "M (threshold dynamics)"}


def short(m):
    return (f"B {m['borders']/1e3:.1f}k C {m['coast']/1e3:.1f}k\ncomp {m['comp']:.2f} lost {m['lost']} gained "
            f"{m['gained']}")


def sweeps(methods, case="sa"):
    g0 = lib2.start_info(case)[0]
    for method in methods:
        R = load(method, case)
        if R is None:
            continue
        for par in sweep2.method_params(method):
            vals = sweep2.SWEEPS[par][0]
            panels = [("input", g0)]
            for v in vals:
                e = R.get(("sweep", par, v))
                if e is None or e[1] is None:
                    panels.append(None)
                    continue
                panels.append((f"{par} {v:g}\n{short(e[0])}", shapely.from_wkb(e[1])))
            draw.grid(f"{OUT}/sweep_{method}_{par}.png", panels, case, ncol=len(panels),
                      suptitle=f"{LABEL.get(method, method)}: {par} (others at default)", w=1.75, h=2.9)


def pairs(methods, case="sa", par="stickiness"):
    g0, tol, pl0 = lib2.start_info(case)
    nm = lib2.names(case)
    A = shapely.area(g0)
    f, axs = plt.subplots(1, len(methods), figsize=(5.2 * len(methods), 4.4), sharey=True, squeeze=False)
    vals = sweep2.SWEEPS[par][0]
    for ax, method in zip(axs[0], methods):
        R = load(method, case)
        runs = [R[("sweep", par, v)][0] for v in vals]
        allp = sorted(set(pl0) | set().union(*[set(r["pl"]) for r in runs]))
        for p in allp:
            L = np.array([r["pl"].get(p, 0.0) for r in runs]) / np.sqrt(min(A[p[0]], A[p[1]]))
            names = {nm[p[0]], nm[p[1]]}
            if names == {"Brazil", "Paraguay"}:
                ax.plot(vals, L, "-o", color="C3", lw=2, ms=3, label="Brazil-Paraguay", zorder=5)
            elif "Brazil" in names:
                ax.plot(vals, L, "-o", color="C0", lw=1.2, ms=2.5, alpha=0.9,
                        label="other Brazil pairs" if "bz" not in ax.__dict__ else None)
                ax.__dict__["bz"] = 1
            elif p not in pl0:
                ax.plot(vals, L, "-o", color="C2", lw=1.0, ms=2.5, label="new pairs" if "np_" not in ax.__dict__ else None)
                ax.__dict__["np_"] = 1
            else:
                ax.plot(vals, L, "-", color="0.6", lw=0.8)
        ax.set_title(f"{LABEL.get(method, method)}", fontsize=9)
        ax.set_xlabel(par)
        if par == "stickiness":
            ax.invert_xaxis()
        ax.legend(fontsize=7, loc="upper right")
    axs[0][0].set_ylabel("border length / sqrt(smaller area)")
    f.suptitle(f"Equal-area South America: border length of every pair against {par} (others at default)", fontsize=9)
    f.tight_layout()
    f.savefig(f"{OUT}/pairs_{par}_{'_'.join(methods)}.png", dpi=150)
    plt.close(f)


def soap(methods=("cur", "Z", "ZC", "M")):
    import sweep2 as sw

    path = f"{lib2.H}/data/soap.pkl"
    res = pickle.load(open(path, "rb")) if os.path.exists(path) else {}
    settings = [dict(strength=1.0, coast_weight=30.0), dict(strength=1.0, coast_weight=3.0),
                dict(strength=1.0, coast_weight=0.0)]
    for method in methods:
        for kw in settings:
            key = (method, tuple(sorted(kw.items())))
            if key in res:
                continue
            full = dict(sw.DEFAULT, **kw)
            if method in ("cur", "M"):
                full.pop("release")
            g, dt, st = sw.run(method, "sa", full)
            m = lib2.metrics("sa", g, dt, 1.0, extra={"stats": st})
            res[key] = (m, shapely.to_wkb(g))
            print(method, kw, {k: m[k] for k in ("comp", "lost", "gained", "int_dev", "coast_water", "arcfit", "time")},
                  flush=True)
            pickle.dump(res, open(path, "wb"))
    g0 = lib2.start_info("sa")[0]
    panels = []
    for method in methods:
        panels.append(("input", g0) if method == methods[0] else None)
        for kw in settings:
            m, w = res[(method, tuple(sorted(kw.items())))]
            panels.append((f"{LABEL.get(method, method)}\nstrength 1, coast_weight {kw['coast_weight']:g}\ncomp "
                           f"{m['comp']:.2f}, 120-deg dev {m['int_dev']:.1f}, lost {m['lost']}",
                           shapely.from_wkb(w)))
    draw.grid(f"{OUT}/soap_bubble.png", panels, "sa", ncol=4, w=2.4, h=3.3,
              suptitle="Soap-bubble check: equal-area South America at strength 1, stickiness 1")
    return res


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "sweeps":
        sweeps(sys.argv[2:])
    elif what == "pairs":
        pairs(sys.argv[2:])
    elif what == "pairs_strength":
        pairs(sys.argv[2:], par="strength")
    elif what == "soap":
        soap(tuple(sys.argv[2:]) or ("cur", "Z", "ZC", "M"))
