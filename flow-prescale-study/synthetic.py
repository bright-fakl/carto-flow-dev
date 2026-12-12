# Synthetic failure cases for the flow-based pre-scaling: an island in a bay, an island in a ring (nested groups),
# interlocking combs with gaps narrower than a grid cell, and two growing squares closer than the sample spacing.
# Called by make_figures.py; writes synthetic_cases.png.
from __future__ import annotations

import math
import time

import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import Polygon, box

from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.algorithm import morph_geometries
from carto_flow.geo_utils.prescale import compute_connected_components, prescale_connected_components
from prescale_flow import flow_prescale


def _dens(g, step=0.05):
    return shapely.segmentize(g, step)


def cases():
    out = []
    # 1. island in a bay: a U-shaped land (two regions) that shrinks, an island in the bay that grows
    u_left = Polygon([(0, 0), (5, 0), (5, 2), (2, 2), (2, 8), (0, 8)])
    u_right = Polygon([(5, 0), (10, 0), (10, 8), (8, 8), (8, 2), (5, 2)])
    island = box(4, 4, 6, 6)
    filler = [box(-16, -16, -10, -10), box(18, 16, 24, 22)]  # two far islands that take up the difference
    geoms = [u_left, u_right, island, *filler]
    vals = [0.25 * u_left.area, 0.25 * u_right.area, 3.0 * island.area, 0, 0]
    out.append(("island in a bay (bay shrinks to 1/4 area, island grows 3x)", geoms, vals))
    # 2. nested: a ring that shrinks, an island in its hole that grows
    ring = Polygon([(0, 0), (10, 0), (10, 10), (0, 10)], [[(3, 3), (7, 3), (7, 7), (3, 7)]])
    inner = box(4.2, 4.2, 5.8, 5.8)
    geoms = [ring, inner, *filler]
    vals = [0.3 * ring.area, 3.0 * inner.area, 0, 0]
    out.append(("nested: ring shrinks to 0.3, island in its hole grows 3x", geoms, vals))
    # 3. interlocking combs with gaps of 0.1 (about a third of a grid cell)
    teeth_a = [box(0, 0, 10, 1)] + [box(0.2 + 2 * k, 1, 1.0 + 2 * k, 6) for k in range(5)]
    teeth_b = [box(0, 7, 10, 8)] + [box(1.1 + 2 * k, 1.1, 1.9 + 2 * k, 7) for k in range(5)]
    a = shapely.union_all(teeth_a)
    b = shapely.union_all(teeth_b)
    geoms = [a, b, *filler]
    vals = [3.0 * a.area, 0.3 * b.area, 0, 0]
    out.append(("interlocking combs, gaps 0.1: lower grows 3x, upper shrinks to 0.3", geoms, vals))
    # 4. two growing squares closer than the sample spacing of the prototype
    s1, s2 = box(0, 0, 4, 4), box(4.01, 0, 8, 4)
    geoms = [s1, s2, *filler]
    vals = [2.5 * s1.area, 2.5 * s2.area, 0, 0]
    out.append(("two squares 0.01 apart, both grow 2.5x", geoms, vals))
    # values: the stated area ratios at mean density 1; the two far islands absorb the difference
    final = []
    for t, gs, v in out:
        v = np.array(v, dtype=float)
        rest = sum(g.area for g in gs[:-2]) - v[:-2].sum()
        v[-2:] = [gs[-2].area + rest / 2, gs[-1].area + rest / 2]
        final.append((t, [_dens(g) for g in gs], v))
    return final


def overlap(geoms):
    tot = 0.0
    for i in range(len(geoms)):
        for j in range(i + 1, len(geoms)):
            tot += shapely.intersection(shapely.make_valid(geoms[i]), shapely.make_valid(geoms[j])).area
    return tot / sum(g.area for g in geoms)


def run_synthetic(here):
    res = []
    cs = cases()
    fig, axs = plt.subplots(len(cs), 5, figsize=(17, 3.4 * len(cs)))
    for r, (title, geoms, vals) in enumerate(cs):
        _, comps = compute_connected_components(geoms)
        areas = np.array([g.area for g in geoms])
        td = vals.sum() / areas.sum()
        today_pre = list(prescale_connected_components(geoms, vals, td, components=comps))
        row = dict(case=title)
        try:
            t0 = time.perf_counter()
            fr = flow_prescale(geoms, vals, comps)
            flow_pre = fr.geometries
            row["flow_seconds"] = time.perf_counter() - t0
            row["flow_scale_vs_target"] = [(float(a), float(b)) for a, b in zip(fr.scale, fr.target_scale, strict=True)]
        except RuntimeError as e:
            flow_pre = None
            row["flow_error"] = str(e)
        opts = MorphOptions(show_progress=False)
        ends = {}
        ends["none"] = morph_geometries(geoms, vals, options=opts)
        ends["today"] = morph_geometries(geoms, vals, options=MorphOptions(show_progress=False, prescale_components=True))
        if flow_pre is not None:
            ends["flow"] = morph_geometries(flow_pre, vals, target_density=td, options=opts)
        row["pre_overlap"] = dict(today=overlap(today_pre), flow=overlap(flow_pre) if flow_pre is not None else None)
        row["end"] = {}
        for v, cg in ends.items():
            e = cg.get_errors()
            row["end"][v] = dict(overlap=overlap(list(cg.get_geometry())), max_err=float(e.max_error_pct),
                                 mean_err=float(e.mean_error_pct), iterations=int(cg.niterations), status=cg.status.name)
        res.append(row)
        panels = [("input", geoms), ("today: after pre-scaling", today_pre), ("flow: after pre-scaling", flow_pre),
                  ("today: end", list(ends["today"].get_geometry())),
                  ("flow: end", list(ends["flow"].get_geometry()) if "flow" in ends else None)]
        cols = ["#9ecae1", "#fdae6b", "#a1d99b", "#dddddd", "#dddddd"]
        shown = geoms[:-2] + today_pre[:-2] + (flow_pre[:-2] if flow_pre is not None else [])
        b = shapely.total_bounds(np.asarray(shown, dtype=object))
        pad = 0.1 * max(b[2] - b[0], b[3] - b[1])
        for c, (t, gs) in enumerate(panels):
            ax = axs[r, c]
            ax.set_aspect("equal")
            ax.set_xticks([])
            ax.set_yticks([])
            if gs is not None:
                for k, g in enumerate(gs[: len(gs) - 2]):
                    g = shapely.make_valid(g)
                    for p in getattr(g, "geoms", [g]):
                        if p.geom_type != "Polygon":
                            continue
                        ax.fill(*p.exterior.xy, color=cols[k % len(cols)], alpha=0.75, lw=0.6, ec="k")
                        for hole in p.interiors:
                            ax.fill(*hole.xy, color="white", lw=0.6, ec="k")
                ov = [shapely.intersection(shapely.make_valid(gs[i]), shapely.make_valid(gs[j]))
                      for i in range(len(gs)) for j in range(i + 1, len(gs))]
                for o in ov:
                    for p in getattr(o, "geoms", [o]):
                        if p.geom_type == "Polygon" and p.area > 0:
                            ax.fill(*p.exterior.xy, color="#d62728", lw=0)
            else:
                ax.text(0.5, 0.5, "infeasible", transform=ax.transAxes, ha="center")
            ax.set_xlim(b[0] - pad, b[2] + pad)
            ax.set_ylim(b[1] - pad, b[3] + pad)
            ax.set_title(t, fontsize=9)
        axs[r, 0].set_ylabel(title, fontsize=8)
    fig.tight_layout()
    fig.savefig(here / "synthetic_cases.png", dpi=95)
    plt.close(fig)
    return res
