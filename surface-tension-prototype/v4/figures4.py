"""Side-by-side figures: flow cartogram, v3, v3 perturbed, recommended faster version; zooms; county map.

uv run python figures4.py [config]      (default config: rec2)
"""
import pickle
import sys
from pathlib import Path

import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE.parent / "v2")]
import figures as F  # noqa: E402  (v2 drawing: same colors, labels and border marks)

CFG = sys.argv[1] if len(sys.argv) > 1 else "rec2"
PERTURBED = {"eq-africa": "jf2"}  # jf1 fails on Africa (island placement on an invalid polygon)


def load(case, which):
    if which == "flow":
        return F.E.geoms_of(case, "flow")
    if which == "v3":
        p = HERE.parent / "v3" / "data" / f"res_{case}_k1_st3.pkl"
    else:
        p = HERE / "data" / f"res_{case}_{which}.pkl"
    return [shapely.from_wkb(b) for b in pickle.loads(p.read_bytes())["geoms"]]


def panels(case):
    return [("flow", "flow cartogram"), ("v3", "v3"),
            (PERTURBED.get(case, "jf1"), "v3, vertices moved by 1e-3 spacing"), (CFG, "faster version")]


ROWS = [["eq-s-america", "eq-asia", "eq-europe"], ["eq-africa", "pop-europe", "pop-us"]]
for k, cases in enumerate(ROWS, 1):
    fig, axs = plt.subplots(len(cases), 4, figsize=(24, 6.4 * len(cases)))
    for row, case in zip(axs, cases):
        flow = F.E.geoms_of(case, "flow")
        for ax, (w, t) in zip(row, panels(case)):
            F.draw(ax, case, load(case, w), flow, f"{F.E.CASES[case]['title']}: {t}", fs=7)
    plt.tight_layout()
    plt.savefig(HERE / f"compare_{k}.png", dpi=70)
    plt.close(fig)

ZOOM = [("eq-s-america", ("CHI", "BOL")), ("eq-asia", ("CHI", "NEP", "TAJ")), ("eq-europe", ("ITA", "CHE")),
        ("eq-europe", ("NOR", "SWE")), ("eq-africa", ("WSA", "MOR")), ("pop-europe", ("Luxe", "Belg")),
        ("pop-europe", ("Norw",)), ("pop-us", ("DE", "MD", "NJ")), ("pop-us", ("ME", "NH"))]
for case, names in ZOOM:
    lab = F.E.CASES[case]["labels"]
    idx = [lab.index(x) for x in names]
    flow = F.E.geoms_of(case, "flow")
    fig, axs = plt.subplots(1, 4, figsize=(22, 5.8))
    for ax, (w, t) in zip(axs, panels(case)):
        g = load(case, w)
        F.draw(ax, case, g, flow, t, fs=9)
        b = shapely.union_all([max(shapely.get_parts(g[i]), key=lambda p: p.area) for i in idx]).bounds
        r = max(b[2] - b[0], b[3] - b[1]) * 0.8
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        ax.set_xlim(cx - r, cx + r)
        ax.set_ylim(cy - r, cy + r)
        ax.title.set_fontsize(8)
    plt.tight_layout()
    plt.savefig(HERE / f"zoom_{case}_{'-'.join(names)}.png", dpi=60)
    plt.close(fig)


def draw_plain(ax, geoms, colors, title):
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            if p.geom_type == "Polygon":
                ax.add_patch(MPoly(np.asarray(p.exterior.coords), fc=colors[i], ec="k", lw=0.2))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=10)


for name in ["tx", "big"]:
    p = HERE / "data" / f"large_{name}.pkl"
    if not p.exists():
        continue
    d = pickle.loads(p.read_bytes())
    flow = [shapely.from_wkb(b) for b in d["flow"]]
    states = sorted(set(d["state"]))
    cmap = plt.get_cmap("tab10")
    rng = np.random.default_rng(0)
    colors = [tuple(np.clip(np.array(cmap(states.index(s) % 10)[:3]) * (0.75 + 0.25 * rng.random()), 0, 1))
              for s in d["state"]]
    res = [("flow cartogram", flow)]
    for cfg, t in (("v3", "v3"), (CFG, "faster version")):
        q = HERE / "data" / f"res_large_{name}_{cfg}.pkl"
        if q.exists():
            res.append((t, [shapely.from_wkb(b) for b in pickle.loads(q.read_bytes())["geoms"]]))
    fig, axs = plt.subplots(1, len(res), figsize=(9 * len(res), 9))
    for ax, (t, g) in zip(np.atleast_1d(axs), res):
        a = shapely.area(np.asarray(g, dtype=object))
        T = d["values"] / d["values"].sum() * a.sum()
        ipq = 4 * np.pi * a / shapely.length(np.asarray(g, dtype=object)) ** 2
        draw_plain(ax, g, colors, f"{len(g)} counties ({', '.join(states)}): {t}\ncompactness mean {ipq.mean():.2f}, "
                                  f"worst {ipq.min():.3f}; area error max {np.abs(a / T - 1).max():.1e}")
    plt.tight_layout()
    plt.savefig(HERE / f"counties_{name}.png", dpi=70)
    plt.close(fig)
