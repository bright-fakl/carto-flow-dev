"""Drawing helpers: every map panel of a case uses the same extent and scale."""

import matplotlib
import numpy as np
import shapely

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon as MPoly  # noqa: E402

import lib2  # noqa: E402

COLS = plt.cm.tab20(np.linspace(0, 1, 20))[[0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]]


def extent(case):
    g0 = lib2.start_info(case)[0]
    e = shapely.total_bounds(g0)
    pad = 0.04 * (e[2] - e[0])
    return (e[0] - pad, e[2] + pad, e[1] - pad, e[3] + pad)


def draw(ax, geoms, title, case="sa", lw=0.5):
    ext = extent(case)
    for i, g in enumerate(geoms):
        for p in shapely.get_parts(g):
            ax.add_patch(MPoly(np.asarray(p.exterior.coords), closed=True, fc=COLS[i % 20], ec="white", lw=lw))
            for h in p.interiors:
                ax.add_patch(MPoly(np.asarray(h.coords), closed=True, fc="white", ec="k", lw=0.3))
    ax.set_xlim(ext[0], ext[1])
    ax.set_ylim(ext[2], ext[3])
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=7)


def grid(path, panels, case="sa", ncol=None, suptitle=None, w=1.9, h=2.7):
    """panels: list of (title, geoms) or None."""
    n = len(panels)
    ncol = ncol or n
    nrow = (n + ncol - 1) // ncol
    f, axs = plt.subplots(nrow, ncol, figsize=(w * ncol, h * nrow), squeeze=False)
    for k, ax in enumerate(axs.ravel()):
        if k < n and panels[k] is not None:
            draw(ax, panels[k][1], panels[k][0], case)
        else:
            ax.axis("off")
    if suptitle:
        f.suptitle(suptitle, fontsize=9)
    f.tight_layout()
    f.savefig(path, dpi=150)
    plt.close(f)
