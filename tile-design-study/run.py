"""Run existing and new layouts on the maps, compute measures, save results and figures.

    uv run python run.py states europe ...      # default: all development maps
"""
import csv
import pickle
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MplPolygon

import common as K
import newlayout as NL

LAYOUTS = ["tiles", "round2", "grid", "lap", "milp"]
SUFFIX = ""


def run_case(case):
    data = K.load(case)
    t0 = time.perf_counter()
    ex = K.run_existing(data)
    mg = K.morphed(case, data)
    ref = K.Reference(data, mg)
    mp, tr, _, _ = ex["tiles"]
    T, dt, _ = NL.lap(mp, tr, ref)
    ex["lap"] = (mp, tr, T, dt)
    T, dt, info = NL.milp_layout(mp, tr, ref)
    print(case, "milp", info, f"{dt:.1f}s", flush=True)
    ex["milp"] = (mp, tr, T, dt)
    res = {}
    for k in LAYOUTS:
        mpk, trk, Tk, dtk = ex[k]
        res[k] = dict(T=Tk, sec=dtk, m=K.measures(mpk, trk, Tk, ref))
        print(f"{case:9s} {k:7s} {dtk:6.1f}s  {K.short(res[k]['m'])}", flush=True)
    return data, ref, ex, res


def draw_ref(ax, ref, labels, title):
    col = K.R.C.colors(np.array([g.centroid.coords[0] for g in ref.geoms]))
    for i, g in enumerate(ref.mgeoms):
        for p in getattr(g, "geoms", [g]):
            ax.add_patch(MplPolygon(np.asarray(p.exterior.coords), fc=col[i], ec="k", lw=0.4))
        c = ref.q[i]
        ax.text(c[0], c[1], labels[i], ha="center", va="center", fontsize=5)
    ax.set_title(title, fontsize=8)
    ax.autoscale_view()


def figure(rows, path):
    """One figure per map: reference and the five layouts, 2 x 3 panels."""
    for case, data, ref, ex, res in rows:
        fig, axs = plt.subplots(2, 3, figsize=(19, 12.5))
        axs = axs.ravel()
        draw_ref(axs[0], ref, data["labels"], f"{case}: reference (equal-area morph)")
        axs[0].set_aspect("equal"); axs[0].axis("off")
        box = np.array([shapely.union_all([ex[k][1].polygons[i] for i in ex[k][2]]).bounds for k in LAYOUTS])
        lo, hi = box[:, :2].min(0), box[:, 2:].max(0)
        pad = 0.04 * (hi - lo).max()
        for ax, k in zip(axs[1:], LAYOUTS):
            mp, tr, T, _ = ex[k]
            u = np.full(len(mp.cen), -1); u[T] = np.arange(mp.n)
            m = res[k]["m"]
            title = (f"{case}: {k} ({res[k]['sec']:.1f} s)\nshape {m['shape_coarse']:.2f}/{m['shape_fine']:.2f}  wrong holes {m['wrong_holes']}  "
                     f"order {m['order_deg']:.0f} deg  salient {m['sal_recall']:.2f}  far contacts {m['far_contacts']}  "
                     f"rules {m['bridge']}/{m['pieces']}/{m['apart']}/{m['opposite']}")
            K.R.C.draw(ax, u, tr, mp.geoms, data["labels"], title, 7)
            ax.set_title(title, fontsize=9)
            ax.set_xlim(lo[0] - pad, hi[0] + pad); ax.set_ylim(lo[1] - pad, hi[1] + pad)
            ax.set_aspect("equal"); ax.axis("off")
        plt.tight_layout()
        plt.savefig(K.HERE / f"fig_{case}{SUFFIX}.png", dpi=70)
        plt.close(fig)


if __name__ == "__main__":
    cases = sys.argv[1:] or K.DEV
    tag = "_".join(cases)
    rows, table = [], []
    for case in cases:
        data, ref, ex, res = run_case(case)
        rows.append((case, data, ref, ex, res))
        for k in LAYOUTS:
            table.append(dict(map=case, layout=k, sec=round(res[k]["sec"], 2), **{c: (round(v, 3) if isinstance(v, float) else v) for c, v in res[k]["m"].items()}))
        (K.HERE / "cache").mkdir(exist_ok=True)
        (K.HERE / "cache" / f"{case}_res.pkl").write_bytes(pickle.dumps({k: res[k]["T"] for k in LAYOUTS}))
    with open(K.HERE / f"results_{tag}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(table[0]))
        w.writeheader(); w.writerows(table)
    figure(rows, None)
