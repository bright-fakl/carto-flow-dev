"""Figures: per case, the flow cartogram, v1 (anchored) and v2 at several stickiness values; zoom figure.

uv run python figures.py <case,...> <variant,...> [suffix]
"""
import pickle
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as MPoly

sys.path.insert(0, str(Path(__file__).parent))
import experiment as E  # noqa: E402

HERE = Path(__file__).parent
TITLES = {"flow": "flow cartogram", "v1": "v1 anchored (s=0.1, outline weight 30)"}
ZOOM = {"eq-s-america": [("BRA",)], "eq-asia": [("CHI",), ("INI",)], "eq-europe": [("DNK", "DEU"), ("FRA", "ITA")],
        "eq-africa": [("MOR", "ALG")], "pop-europe": [("Denm", "Germ"), ("Fran", "Ital")], "pop-us": []}


def load(case, vn):
    if vn in ("flow", "v1", "input"):
        return E.geoms_of(case, vn), {}
    d = pickle.loads((E.DATA / f"res_{case}_{vn}.pkl").read_bytes())
    return [shapely.from_wkb(b) for b in d["geoms"]], d["stats"]


def title_of(vn):
    if vn in TITLES:
        return TITLES[vn]
    kw = dict(E.BASE, **E.VARIANTS[vn])
    return f"v2 stickiness {2 - kw['lam']:.2g} (lam={kw['lam']:g})" + (", no thinness gate" if kw.get('spike') is None else "") + (f", outline weight {kw['mu']:g}" if kw['mu'] != 30 else "") + (f", s={kw['s']:g}" if kw['s'] != 0.3 else "") + (", P^2/T form" if kw['form'] == "q2" else "")


def centers(geoms):
    return [max(shapely.get_parts(g), key=lambda p: p.area).representative_point() for g in geoms]


def draw(ax, case, geoms, flow, title, fs=6, marks=True):
    c = E.CASES[case]
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            if p.geom_type != "Polygon":
                continue
            ax.add_patch(MPoly(np.asarray(p.exterior.coords), fc=c["colors"][i], ec="k", lw=0.4))
            for h in p.interiors:
                ax.add_patch(MPoly(np.asarray(h.coords), fc="w", ec="k", lw=0.4))
    cs = centers(geoms)
    for i, p in enumerate(cs):
        ax.text(p.x, p.y, c["labels"][i], ha="center", va="center", fontsize=fs, clip_on=True)
    m = E.metrics(case, geoms, flow)
    if marks and geoms is not flow:
        fa, ga = E.adjacency(flow), E.adjacency(geoms)
        for pairs, col in ((fa - ga, "red"), (ga - fa, "blue")):
            for a, b in pairs:
                ax.plot([cs[a].x, cs[b].x], [cs[a].y, cs[b].y], color=col, lw=1.6, ls="--" if col == "red" else "-")
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"{title}\ncompactness mean {m['ipq_mean']:.2f}, worst {m['ipq_min']:.2f} ({m['ipq_min_name']}); "
                 f"lost {len(m['lost'])}, gained {len(m['gained'])}", fontsize=9)
    return m


def main(cases, variants, suffix=""):
    for case in cases:
        flow = E.geoms_of(case, "flow")
        vs = ["flow", "v1"] + variants
        n = len(vs)
        cols = 4 if n > 4 else n
        rows = int(np.ceil(n / cols))
        fig, axs = plt.subplots(rows, cols, figsize=(6 * cols, 6.2 * rows))
        axs = np.atleast_1d(axs).ravel()
        for ax, vn in zip(axs, vs):
            g, st = load(case, vn)
            draw(ax, case, g, flow, title_of(vn))
        for ax in axs[n:]:
            ax.axis("off")
        fig.suptitle(f"{E.CASES[case]['title']}: red dashed = adjacency released, blue = adjacency created", fontsize=13)
        plt.tight_layout()
        plt.savefig(HERE / f"{case}{suffix}.png", dpi=65)
        plt.close(fig)
        # zooms on named cases
        for names in ZOOM.get(case, []):
            lab = E.CASES[case]["labels"]
            idx = [lab.index(x) for x in names]
            zc = 4 if n > 4 else n
            zr = int(np.ceil(n / zc))
            fig, axs = plt.subplots(zr, zc, figsize=(5.5 * zc, 5.8 * zr))
            axs = np.atleast_1d(axs).ravel()
            for ax in axs[n:]:
                ax.axis("off")
            for ax, vn in zip(axs, vs):
                g, _ = load(case, vn)
                draw(ax, case, g, flow, title_of(vn), fs=8)
                b = shapely.union_all([max(shapely.get_parts(g[i]), key=lambda p: p.area) for i in idx]).bounds
                w = max(b[2] - b[0], b[3] - b[1]) * 0.8
                cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
                ax.set_xlim(cx - w, cx + w)
                ax.set_ylim(cy - w, cy + w)
                ax.title.set_fontsize(7)
            plt.tight_layout()
            plt.savefig(HERE / f"zoom_{case}_{'-'.join(names)}{suffix}.png", dpi=55)
            plt.close(fig)


if __name__ == "__main__":
    main(sys.argv[1].split(","), sys.argv[2].split(","), *(sys.argv[3:4]))
