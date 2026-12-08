"""Figures of the follow-up study (PNG, 150 dpi, figs/). Every map panel of a case has the same extent and scale.

usage: python figs3.py [NAME ...]   names: m_islands m_speed stick brazil exposure zc2_speed m_maps (default all)
"""

import os
import pickle
import sys

import draw
import lib2
import numpy as np
import shapely

OUT = lib2.H + "/figs"
D = lib2.H + "/data"


def load(name):
    p = f"{D}/{name}.pkl"
    return pickle.load(open(p, "rb")) if os.path.exists(p) else None


def lab(m):
    return f"comp {m['comp']:.2f} dev {m['int_dev']:.1f} lost {m['lost']}"


def m_islands():
    g0 = lib2.start_info("sa")[0]
    panels = []
    for s, title in [("d", "strength 0.3, cw 30"), ("s30", "strength 1, cw 30"), ("s3", "strength 1, cw 3"),
                     ("s0", "strength 1, cw 0")]:
        lad, isl = load(f"m_ladder_{s}"), load(f"m_islands_{s}")
        for name, src, key in [("M (previous)", lad, "base"), ("M + components", isl, "band+components"),
                               ("fast M + components", isl, "coarse+components")]:
            m, w = src[key][:2]
            panels.append((f"{name}\n{title}\n{lab(m)}", shapely.from_wkb(w)))
    draw.grid(f"{OUT}/m_islands.png", [("input", g0)] + [None, None] + panels, "sa", ncol=3,
              suptitle="M on equal-area South America: previous scheme, with separate components, fast with "
              "separate components", w=2.4, h=3.0)


def m_speed():
    panels = []
    for s, title in [("d", "s 0.3, cw 30"), ("s30", "s 1, cw 30"), ("s3", "s 1, cw 3"), ("s0", "s 1, cw 0")]:
        lad = load(f"m_ladder_{s}")
        for key in ["base", "base-neighbor", "+band", "band+coarse8", "+coarse"]:
            m, w, st = lad[key]
            panels.append((f"{key} ({title})\n{m['time']:.1f} s, {lab(m)}", shapely.from_wkb(w)))
    draw.grid(f"{OUT}/m_speed.png", panels, "sa", ncol=5,
              suptitle="M speed-ups: baseline, baseline at strength x 0.98, band (fft32, water free, band), "
              "coarse-to-fine with 8 and 4 pixel widths", w=2.3, h=2.9)


def stick():
    K = [0.0, 0.3, 0.6, 0.9, 1.0]
    for cfg in ["s1c0", "s1c30"]:
        panels = []
        for case in ["sa", "us", "eu"]:
            d = load(f"stick_{case}")
            for k in K:
                m, w = d[(cfg, k)]
                panels.append((f"{case} stickiness {k:g} (cost {2 - k:g})\nborders {m['borders'] / 1e3:.0f}k "
                               f"coast {m['coast'] / 1e3:.0f}k comp {m['comp']:.2f}", shapely.from_wkb(w), case))
        f, axs = draw.plt.subplots(3, 5, figsize=(5 * 2.4, 3 * 2.8))
        for ax, (t, g, case) in zip(axs.ravel(), panels):
            draw.draw(ax, g, t, case)
        f.suptitle(f"ZC2 stickiness sweep at strength 1, coast weight {cfg.split('c')[1]}", fontsize=9)
        f.tight_layout()
        f.savefig(f"{OUT}/stick_{cfg}.png", dpi=150)
        draw.plt.close(f)


def brazil():
    panels = [("input", lib2.start_info("sa")[0])]
    from brazil import per_region

    for cw in [0, 30]:
        d = load(f"brazil_{cw}")
        for t, w, _ in d["snaps"]:
            g = shapely.from_wkb(w)
            f = per_region(g)[0]
            panels.append((f"cw {cw}, t {t:.1f} (strength {t:.1f})\nBrazil coast share {f[4]:.2f}", g))
    panels.insert(6, None)
    draw.grid(f"{OUT}/brazil_steps.png", panels, "sa", ncol=6,
              suptitle="ZC2 continuation steps at strength 1 (Brazil purple; input coast share 0.33)", w=2.2, h=2.9)


def exposure():
    from brazil import per_region

    for case, opt, vals in [("sa", "exposure", [0.0, 0.2, 0.4, 0.6]), ("sa", "coast_floor", [0.0, 0.3, 0.6, 0.9]),
                            ("us", "exposure", [0.0, 0.2, 0.4, 0.6]), ("us", "coast_floor", [0.0, 0.4, 0.6, 1.0])]:
        d = load(f"{opt}_{case}")
        panels = []
        for cw in [0.0, 3.0, 30.0]:
            for v in vals:
                m, w = d[(cw, v)]
                g = shapely.from_wkb(w)
                extra = f", Brazil {per_region(g)[0][4]:.2f}" if case == "sa" else ""
                panels.append((f"cw {cw:g}, {opt} {v:g}\ncomp {m['comp']:.2f}{extra}", g))
        draw.grid(f"{OUT}/{opt}_{case}.png", panels, case, ncol=4,
                  suptitle=f"ZC2 at strength 1 with {opt} (0 = without)", w=2.5 if case == "sa" else 3.2,
                  h=3.0 if case == "sa" else 2.4)


def zc2_speed():
    d = load("zc2_speed_sa")
    panels = []
    for s in ["default", "s1c30", "s1c0", "k0"]:
        for v in ["base", "cache_order", "early_move", "steps3"]:
            m, w, st = d[(s, v)]
            panels.append((f"{s} {v}\n{m['time']:.1f} s, comp {m['comp']:.2f}, lost {m['lost']}", shapely.from_wkb(w)))
    draw.grid(f"{OUT}/zc2_speed.png", panels, "sa", ncol=4,
              suptitle="ZC2 speed-up variants on equal-area South America", w=2.4, h=2.9)


def m_maps():
    for case in ["us", "eu", "af"]:
        d = load(f"m_maps_fast_{case}")
        st = load(f"stick_{case}")
        if d is None:
            continue
        panels = [("input", lib2.start_info(case)[0], case)]
        for key, title in [(("sweep", "strength", 0.3), "s 0.3, cw 30"), (("sweep", "strength", 1.0), "s 1, cw 30"),
                           (("sweep", "coast_weight", 0.0), "s 1, cw 0")]:
            if key in d and d[key][1] is not None:
                m = d[key][0]
                panels.append((f"fast M {title}\n{m['time']:.0f} s, {lab(m)}", shapely.from_wkb(d[key][1]), case))
        for cfg, title in [("s1c30", "s 1, cw 30"), ("s1c0", "s 1, cw 0")]:
            m, w = st[(cfg, 1.0)]
            panels.append((f"ZC2 {title}\n{lab(m)}", shapely.from_wkb(w), case))
        f, axs = draw.plt.subplots(1, len(panels), figsize=(len(panels) * 2.8, 2.8))
        for ax, (t, g, c) in zip(axs.ravel(), panels):
            draw.draw(ax, g, t, c)
        f.tight_layout()
        f.savefig(f"{OUT}/m_maps_{case}.png", dpi=150)
        draw.plt.close(f)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["m_islands", "m_speed", "stick", "brazil", "exposure", "zc2_speed", "m_maps"]:
        globals()[name]()
        print("done", name, flush=True)
