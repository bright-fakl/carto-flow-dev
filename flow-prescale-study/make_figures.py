# Produces the figures and measurements of the flow-based pre-scaling study: for the world (Mollweide) and the
# US states with Alaska, Hawaii and Puerto Rico (US National Atlas Equal Area), three variants (no pre-scaling,
# today's prescale_components, the flow-based pre-scaling of prescale_flow.py), each followed by the normal morph;
# offshore probe points; shape measures of the large groups and regions; synthetic failure cases.
# Run from a carto-flow checkout: uv run python make_figures.py  (writes PNGs and measurements.json next to itself;
# morph results are cached in $PRESCALE_CACHE, default /tmp/flow-prescale-cache).
from __future__ import annotations

import json
import math
import os
import pickle
import sys
import time
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
import shapely.affinity
from matplotlib.collections import PatchCollection
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MPath

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prescale_flow import flow_prescale  # noqa: E402

from carto_flow.data import load_us_census, load_world  # noqa: E402
from carto_flow.flow_cartogram import MorphOptions  # noqa: E402
from carto_flow.flow_cartogram.algorithm import morph_geometries  # noqa: E402
from carto_flow.geo_utils import densify_coverage  # noqa: E402
from carto_flow.geo_utils.prescale import (  # noqa: E402
    compute_connected_components,
    prescale_connected_components,
    prescale_scalings,
    scale_points,
)

CACHE = Path(os.environ.get("PRESCALE_CACHE", "/tmp/flow-prescale-cache"))
CACHE.mkdir(parents=True, exist_ok=True)
VARIANTS = ["none", "today", "flow"]
VLABEL = {"none": "no pre-scaling", "today": "today's pre-scaling", "flow": "flow-based pre-scaling"}
warnings.filterwarnings("ignore", category=UserWarning)


# ----------------------------------------------------------------------------------------------------------------
# inputs
# ----------------------------------------------------------------------------------------------------------------


def load_case(case):
    if case == "world":
        df = load_world().to_crs("ESRI:54009")
        df = densify_coverage(df, 50_000)
        names = list(df["name"].values)
        values = df["pop_est"].values.astype(float)
        lonlat = load_world()
        alaska_part = _part_index(lonlat.geometry.iloc[names.index("United States of America")], lambda p: p.x < -140)
        shapes = [
            ("Antarctica", [names.index("Antarctica")], None),
            ("Greenland", [names.index("Greenland")], None),
            ("Australia", [names.index("Australia")], None),
            ("Alaska (part of USA)", [names.index("United States of America")], alaska_part),
            ("Russia", [names.index("Russia")], None),
            ("Canada", [names.index("Canada")], None),
            ("Japan", [names.index("Japan")], None),
            ("Taiwan", [names.index("Taiwan")], None),
        ]
        distances = [25e3, 50e3, 100e3, 200e3]
    else:
        df = load_us_census(contiguous_only=False).to_crs("EPSG:9311")
        names = list(df["State Name"].values)
        values = df["Population"].values.astype(float)
        shapes = [
            ("Alaska", [names.index("Alaska")], None),
            ("Hawaii", [names.index("Hawaii")], None),
            ("Puerto Rico", [names.index("Puerto Rico")], None),
            ("Texas", [names.index("Texas")], None),
            ("California", [names.index("California")], None),
            ("Florida", [names.index("Florida")], None),
        ]
        distances = [10e3, 25e3, 50e3, 100e3]
    geoms = list(df.geometry.values)
    _, comps = compute_connected_components(geoms)
    if case == "world":
        main = max(comps, key=len)
        shapes.append(("main group (Afro-Eurasia + Americas)", list(main), None))
    else:
        main = max(comps, key=len)
        shapes.append(("contiguous US (group)", list(main), None))
    return dict(case=case, geoms=geoms, values=values, names=names, comps=comps, shapes=shapes, distances=distances)


def _part_index(geom, pred):
    parts = list(getattr(geom, "geoms", [geom]))
    cand = [(p.area, k) for k, p in enumerate(parts) if pred(p.representative_point())]
    return max(cand)[1]


def make_probes(C, per_distance=500):
    """Points at fixed distances outside the coasts; each belongs to the group whose coast is nearest."""
    geoms, comps = C["geoms"], C["comps"]
    gunion = [shapely.union_all([geoms[i] for i in c]) for c in comps]
    land = shapely.union_all(gunion)
    pts, dist, owner = [], [], []
    for d in C["distances"]:
        ring = shapely.buffer(land, d, quad_segs=8).boundary
        n = per_distance
        s = np.linspace(0, ring.length, n, endpoint=False)
        cand = shapely.line_interpolate_point(ring, s)
        dg = np.array([shapely.distance(cand, gu) for gu in gunion])  # (groups, n)
        own = dg.argmin(0)
        dmin = dg.min(0)
        dg_other = np.where(np.arange(len(gunion))[:, None] == own[None, :], np.inf, dg).min(0)
        keep = (np.abs(dmin - d) < 0.02 * d) & (dg_other > 2 * d)
        xy = shapely.get_coordinates(cand[keep])
        pts.append(xy)
        dist += [d] * len(xy)
        owner += list(own[keep])
    return np.vstack(pts), np.array(dist), np.array(owner)


# ----------------------------------------------------------------------------------------------------------------
# runs
# ----------------------------------------------------------------------------------------------------------------


def run_case(case, force=False):
    cache = CACHE / f"{case}.pkl"
    if cache.exists() and not force:
        with open(cache, "rb") as f:
            out = pickle.load(f)
        if os.environ.get("RERUN_FLOW"):
            _run_flow(out)
            with open(cache, "wb") as f:
                pickle.dump(out, f)
        return out
    C = load_case(case)
    geoms, values, comps = C["geoms"], C["values"], C["comps"]
    probes, pdist, powner = make_probes(C)
    areas = np.array([g.area for g in geoms])
    target_density = values.sum() / areas.sum()
    opts = MorphOptions(show_progress=False)
    out = dict(C=C, probes=probes, pdist=pdist, powner=powner, runs={})

    # no pre-scaling
    t0 = time.perf_counter()
    cg = morph_geometries(geoms, values, probes=probes, options=opts)
    out["runs"]["none"] = dict(
        pre_geoms=list(geoms), pre_probes=probes.copy(), pre_seconds=0.0, total_seconds=time.perf_counter() - t0,
        **_result(cg),
    )

    # today's pre-scaling (the state after it, recomputed exactly as morph_geometries does it)
    t0 = time.perf_counter()
    sc = prescale_scalings(geoms, values, target_density, components=comps)
    pre = list(prescale_connected_components(geoms, values, target_density, components=comps))
    pre_probes, _ = scale_points(probes, geoms, sc)
    pre_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    cg = morph_geometries(geoms, values, probes=probes, options=MorphOptions(show_progress=False, prescale_components=True))
    out["runs"]["today"] = dict(
        pre_geoms=pre, pre_probes=pre_probes, pre_seconds=pre_s, total_seconds=time.perf_counter() - t0, **_result(cg)
    )

    _run_flow(out)
    with open(cache, "wb") as f:
        pickle.dump(out, f)
    return out


def _run_flow(out):
    """Flow-based pre-scaling, then the normal morph with the same target density."""
    C, probes = out["C"], out["probes"]
    geoms, values, comps = C["geoms"], C["values"], C["comps"]
    target_density = values.sum() / sum(g.area for g in geoms)
    opts = MorphOptions(show_progress=False)
    t0 = time.perf_counter()
    r = flow_prescale(geoms, values, comps, points=probes)
    pre_s = time.perf_counter() - t0
    cg = morph_geometries(r.geometries, values, target_density=target_density, probes=r.points, options=opts)
    out["runs"]["flow"] = dict(
        pre_geoms=r.geometries, pre_probes=r.points, pre_seconds=pre_s, total_seconds=time.perf_counter() - t0,
        flow_info=dict(scale=r.scale, target_scale=r.target_scale, n_substeps=r.n_substeps,
                       n_constraints_max=r.n_constraints_max, min_gap_ratio=r.min_gap_ratio,
                       max_violation=r.max_violation, rotation_deg=r.rotation_deg, shift=r.shift),
        **_result(cg),
    )


def _result(cg):
    err = cg.get_errors()
    return dict(
        end_geoms=list(cg.get_geometry()),
        end_probes=np.array(cg.best.probe_positions),
        iterations=int(cg.niterations),
        status=str(cg.status.name if hasattr(cg.status, "name") else cg.status),
        mean_err=float(err.mean_error_pct),
        max_err=float(err.max_error_pct),
    )


# ----------------------------------------------------------------------------------------------------------------
# measures
# ----------------------------------------------------------------------------------------------------------------


def overlap(geoms):
    geoms = [shapely.make_valid(g) for g in geoms]
    tree = shapely.STRtree(geoms)
    a, b = tree.query(geoms, predicate="intersects")
    keep = a < b
    inter = shapely.area(shapely.intersection(np.asarray(geoms, dtype=object)[a[keep]], np.asarray(geoms, dtype=object)[b[keep]]))
    total = sum(g.area for g in geoms)
    big = inter > 1e-6 * total
    return float(inter.sum() / total), int(big.sum())


def shape_of(geoms, regions, part):
    if part is not None:
        g = list(geoms[regions[0]].geoms)[part]
    elif len(regions) == 1:
        g = geoms[regions[0]]
    else:
        g = shapely.union_all([shapely.make_valid(geoms[i]) for i in regions])
    return shapely.make_valid(g)


def normalize(g):
    c = g.centroid
    k = 1 / math.sqrt(g.area)
    return shapely.affinity.affine_transform(g, [k, 0, 0, k, -k * c.x, -k * c.y])


def iou_similarity(a, b):
    """Intersection over union of a and b after the best similarity alignment (equal areas, centroids, rotation)."""
    a = shapely.simplify(normalize(a), 0.002)
    b = shapely.simplify(normalize(b), 0.002)

    def iou(th):
        bb = shapely.affinity.rotate(b, th, origin=(0, 0))
        i = shapely.intersection(a, bb).area
        return i / (a.area + bb.area - i)

    best = max((iou(t), t) for t in np.arange(0, 360, 5))
    for step in (1.0, 0.2, 0.04):
        best = max([best] + [(iou(best[1] + d), best[1] + d) for d in np.arange(-5, 5.01, 1) * step])
    return float(best[0])


def elongation(g):
    """sqrt of the ratio of the principal second moments of area (1 for a disk)."""
    g = normalize(g)
    pts = []
    for poly in getattr(g, "geoms", [g]):
        poly = shapely.orient_polygons(poly)
        for ring in [poly.exterior, *poly.interiors]:
            pts.append(np.asarray(ring.coords))
    jxx = jyy = jxy = 0.0
    for xy in pts:
        x0, y0, x1, y1 = xy[:-1, 0], xy[:-1, 1], xy[1:, 0], xy[1:, 1]
        cr = x0 * y1 - x1 * y0
        jyy += np.sum(cr * (x0**2 + x0 * x1 + x1**2)) / 12
        jxx += np.sum(cr * (y0**2 + y0 * y1 + y1**2)) / 12
        jxy += np.sum(cr * (x0 * y1 + 2 * x0 * y0 + 2 * x1 * y1 + x1 * y0)) / 24
    ev = np.linalg.eigvalsh(np.array([[jyy, jxy], [jxy, jxx]]))
    return float(math.sqrt(abs(ev[1]) / max(abs(ev[0]), 1e-30)))


def inscribed(g):
    """Radius of the largest inscribed circle over the radius of the disk of equal area (1 for a disk)."""
    g = normalize(g)
    r = shapely.maximum_inscribed_circle(g, tolerance=1e-3).length
    return float(r / math.sqrt(1 / math.pi))


def probe_stats(D, v, stage):
    C = D["C"]
    run = D["runs"][v]
    geoms = run[f"{stage}_geoms"]
    pts = run[f"{stage}_probes"]
    land = shapely.union_all([shapely.make_valid(g) for g in geoms])
    on_land = shapely.contains_xy(land, pts[:, 0], pts[:, 1]) | shapely.intersects_xy(land, pts[:, 0], pts[:, 1])
    gunion0 = [shapely.union_all([C["geoms"][i] for i in c]) for c in C["comps"]]
    gunion = [shapely.union_all([shapely.make_valid(geoms[i]) for i in c]) for c in C["comps"]]
    scale = np.array([math.sqrt(gunion[k].area / gunion0[k].area) for k in range(len(gunion))])
    own = D["powner"]
    dnow = np.array([shapely.distance(gunion[own[i]], shapely.Point(pts[i])) for i in range(len(pts))])
    ratio = dnow / (D["pdist"] * scale[own])
    res = {}
    for d in C["distances"]:
        sel = D["pdist"] == d
        rr = ratio[sel & ~on_land]
        res[int(d / 1e3)] = dict(
            n=int(sel.sum()),
            on_land=float(on_land[sel].mean()),
            ratio_median=float(np.median(rr)) if len(rr) else float("nan"),
            ratio_p10=float(np.percentile(rr, 10)) if len(rr) else float("nan"),
            ratio_p90=float(np.percentile(rr, 90)) if len(rr) else float("nan"),
        )
    return res


def min_gaps(geoms, comps):
    gunion = [shapely.union_all([shapely.make_valid(geoms[i]) for i in c]) for c in comps]
    tree = shapely.STRtree(gunion)
    gaps = []
    for k, gu in enumerate(gunion):
        for j in tree.query(gu, predicate="dwithin", distance=500e3):
            if j > k:
                gaps.append(shapely.distance(gu, gunion[j]))
    return np.array(gaps)


def measure(D):
    C = D["C"]
    M = dict(case=C["case"], variants={})
    g0 = C["geoms"]
    base = {lab: shape_of(g0, reg, part) for lab, reg, part in C["shapes"]}
    M["input"] = {lab: dict(elong=elongation(s), inscribed=inscribed(s)) for lab, s in base.items()}
    M["input_overlap"] = overlap(g0)
    for v in VARIANTS:
        run = D["runs"][v]
        m = dict(
            iterations=run["iterations"], status=run["status"], mean_err=run["mean_err"], max_err=run["max_err"],
            pre_seconds=run["pre_seconds"], total_seconds=run["total_seconds"],
        )
        for stage in ("pre", "end"):
            if v == "none" and stage == "pre":
                continue
            geoms = run[f"{stage}_geoms"]
            m[f"{stage}_overlap"] = overlap(geoms)
            m[f"{stage}_shapes"] = {}
            for lab, reg, part in C["shapes"]:
                s = shape_of(geoms, reg, part)
                m[f"{stage}_shapes"][lab] = dict(
                    iou=iou_similarity(base[lab], s), elong=elongation(s), inscribed=inscribed(s),
                    area_ratio=s.area / base[lab].area,
                )
            m[f"{stage}_probes"] = probe_stats(D, v, stage)
        if v != "none":
            gaps0 = min_gaps(g0, C["comps"])
            gaps1 = min_gaps(run["pre_geoms"], C["comps"])
            m["pre_gaps"] = dict(min_before=float(gaps0.min()) if len(gaps0) else None,
                                 min_after=float(gaps1.min()) if len(gaps1) else None,
                                 n_zero_after=int((gaps1 <= 0).sum()))
        if "flow_info" in run:
            fi = run["flow_info"]
            m["flow_info"] = dict(n_substeps=fi["n_substeps"], n_constraints_max=fi["n_constraints_max"],
                                  min_gap_ratio=fi["min_gap_ratio"], max_violation=fi["max_violation"],
                                  moved=[(C["names"][C["comps"][k][0]], float(fi["scale"][k]), float(fi["target_scale"][k]),
                                          float(fi["shift"][k] / 1e3), float(fi["rotation_deg"][k]))
                                         for k in range(len(fi["scale"]))
                                         if abs(math.log(fi["scale"][k] / fi["target_scale"][k])) > 0.01 or fi["shift"][k] > 1e3])
        M["variants"][v] = m
    return M


# ----------------------------------------------------------------------------------------------------------------
# figures
# ----------------------------------------------------------------------------------------------------------------


def _patch(geom):
    verts, codes = [], []
    for poly in getattr(geom, "geoms", [geom]):
        if poly.is_empty or poly.geom_type != "Polygon":
            continue
        for ring in [poly.exterior, *poly.interiors]:
            xy = np.asarray(ring.coords)
            verts.append(xy)
            codes += [MPath.MOVETO] + [MPath.LINETO] * (len(xy) - 2) + [MPath.CLOSEPOLY]
    if not verts:
        return None
    return PathPatch(MPath(np.vstack(verts), codes))


def draw(ax, geoms, colors, lw=0.2, edge="#333333"):
    patches, cols = [], []
    for g, c in zip(geoms, colors, strict=True):
        g = shapely.make_valid(g)
        if g.geom_type == "GeometryCollection":
            g = shapely.union_all([p for p in g.geoms if p.geom_type in ("Polygon", "MultiPolygon")])
        p = _patch(g)
        if p is not None:
            patches.append(p)
            cols.append(c)
    pc = PatchCollection(patches, facecolor=cols, edgecolor=edge, linewidth=lw)
    ax.add_collection(pc)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def group_colors(C):
    pal = ["#c9d6e8", "#e8d3c9", "#d3e8c9", "#e8e1c9", "#dcc9e8", "#c9e8e4"]
    col = [None] * len(C["geoms"])
    order = sorted(range(len(C["comps"])), key=lambda k: -len(C["comps"][k]))
    for rank, k in enumerate(order):
        for i in C["comps"][k]:
            col[i] = pal[rank % len(pal)]
    return col


def overlap_geoms(geoms):
    geoms = [shapely.make_valid(g) for g in geoms]
    tree = shapely.STRtree(geoms)
    a, b = tree.query(geoms, predicate="intersects")
    out = [shapely.intersection(geoms[i], geoms[j]) for i, j in zip(a, b) if i < j]
    return [o for o in out if o.area > 0]


def fig_overview(D, fname, bounds=None):
    C = D["C"]
    col = group_colors(C)
    fig, axs = plt.subplots(2, 3, figsize=(18, 8.5 if C["case"] == "world" else 9.5))
    panels = [
        (axs[0, 0], C["geoms"], "input"),
        (axs[0, 1], D["runs"]["today"]["pre_geoms"], "after today's pre-scaling (overlaps in red)"),
        (axs[0, 2], D["runs"]["flow"]["pre_geoms"], "after flow-based pre-scaling (overlaps in red)"),
    ] + [(axs[1, k], D["runs"][v]["end_geoms"], f"end: {VLABEL[v]}") for k, v in enumerate(VARIANTS)]
    for ax, geoms, title in panels:
        draw(ax, geoms, col)
        ov = overlap_geoms(geoms)
        if ov and "input" not in title:
            draw(ax, ov, ["#d62728"] * len(ov), lw=0.6, edge="#d62728")
        ax.set_title(title, fontsize=11)
        b = bounds or shapely.total_bounds(np.asarray(C["geoms"], dtype=object))
        pad = 0.04 * (b[2] - b[0])
        ax.set_xlim(b[0] - pad, b[2] + pad)
        ax.set_ylim(b[1] - pad, b[3] + pad)
    fig.tight_layout()
    fig.savefig(HERE / fname, dpi=110)
    plt.close(fig)


def fig_zoom(D, fname, window, title):
    """Same window (in map coordinates) in every panel: input, both pre-scalings, three ends."""
    C = D["C"]
    col = group_colors(C)
    fig, axs = plt.subplots(2, 3, figsize=(15, 9.5))
    panels = [
        (axs[0, 0], C["geoms"], D["probes"], "input"),
        (axs[0, 1], D["runs"]["today"]["pre_geoms"], D["runs"]["today"]["pre_probes"], "after today's pre-scaling"),
        (axs[0, 2], D["runs"]["flow"]["pre_geoms"], D["runs"]["flow"]["pre_probes"], "after flow-based pre-scaling"),
    ] + [(axs[1, k], D["runs"][v]["end_geoms"], D["runs"][v]["end_probes"], f"end: {VLABEL[v]}") for k, v in enumerate(VARIANTS)]
    cmap = plt.get_cmap("viridis")
    ds = C["distances"]
    for ax, geoms, pts, t in panels:
        draw(ax, geoms, col, lw=0.4)
        ov = overlap_geoms(geoms)
        if ov and t != "input":
            draw(ax, ov, ["#d62728"] * len(ov), lw=0.8, edge="#d62728")
        for k, d in enumerate(ds):
            sel = D["pdist"] == d
            ax.scatter(pts[sel, 0], pts[sel, 1], s=4, color=cmap(k / (len(ds) - 1)), zorder=3,
                       label=f"{d / 1e3:.0f} km offshore" if t == "input" else None)
        ax.set_xlim(window[0], window[2])
        ax.set_ylim(window[1], window[3])
        ax.set_title(t, fontsize=11)
    axs[0, 0].legend(loc="lower left", fontsize=8, markerscale=3)
    fig.suptitle(title, fontsize=13)
    fig.tight_layout()
    fig.savefig(HERE / fname, dpi=110)
    plt.close(fig)


def fig_shapes(D, fname):
    """Every tracked shape, normalized to unit area and aligned to the input (best rotation), outline over the input."""
    C = D["C"]
    shapes = C["shapes"]
    fig, axs = plt.subplots(len(shapes), 5, figsize=(16, 3.1 * len(shapes)))
    cols = [("today", "pre"), ("flow", "pre"), ("none", "end"), ("today", "end"), ("flow", "end")]
    for r, (lab, reg, part) in enumerate(shapes):
        a = normalize(shape_of(C["geoms"], reg, part))
        for c, (v, stage) in enumerate(cols):
            ax = axs[r, c]
            b = normalize(shape_of(D["runs"][v][f"{stage}_geoms"], reg, part))
            th = _best_angle(a, b)
            b = shapely.affinity.rotate(b, th, origin=(0, 0))
            draw(ax, [a], ["#dddddd"], lw=0.0)
            draw(ax, [b], ["none"], lw=0.9, edge="#1f4e9c")
            ext = max(np.abs(shapely.total_bounds(np.asarray([a, b], dtype=object)))) * 1.05
            ax.set_xlim(-ext, ext)
            ax.set_ylim(-ext, ext)
            if r == 0:
                ax.set_title(("after pre-scaling: " if stage == "pre" else "end: ") + VLABEL[v], fontsize=10)
            if c == 0:
                ax.set_ylabel(lab, fontsize=10)
    fig.suptitle("Shapes normalized to equal area, rotated to fit the input (gray); outline = result", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(HERE / fname, dpi=100)
    plt.close(fig)


def _best_angle(a, b):
    a = shapely.simplify(a, 0.002)
    b = shapely.simplify(b, 0.002)

    def iou(th):
        bb = shapely.affinity.rotate(b, th, origin=(0, 0))
        i = shapely.intersection(a, bb).area
        return i / (a.area + bb.area - i)

    best = max((iou(t), t) for t in np.arange(0, 360, 5))
    for step in (1.0, 0.2):
        best = max([best] + [(iou(best[1] + d), best[1] + d) for d in np.arange(-5, 5.01, 1) * step])
    return best[1]


def window_around(geoms, idx, factor=1.6, aspect=1.0):
    b = shapely.total_bounds(np.asarray([geoms[i] for i in idx], dtype=object))
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    w = max(b[2] - b[0], (b[3] - b[1]) * aspect) * factor
    h = w / aspect
    return (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)


# ----------------------------------------------------------------------------------------------------------------
# main
# ----------------------------------------------------------------------------------------------------------------


def main():
    results = {}
    for case in ("us", "world"):
        D = run_case(case)
        C = D["C"]
        results[case] = measure(D)
        fig_overview(D, f"{case}_overview.png")
        fig_shapes(D, f"{case}_shapes.png")
        n = C["names"]
        if case == "world":
            zooms = [
                ("world_zoom_east_asia.png", (9.0e6, 0.5e6, 16.5e6, 6.5e6), "East Asia: Taiwan, Japan, Philippines"),
                ("world_zoom_caribbean.png", (-9.0e6, 1.0e6, -5.5e6, 3.8e6), "Caribbean: Cuba, Hispaniola, Jamaica, Puerto Rico"),
                ("world_zoom_north_atlantic.png", (-3.5e6, 4.8e6, 2.0e6, 9.2e6), "North Atlantic: Iceland, Ireland, United Kingdom"),
                ("world_zoom_greenland.png", (-5.0e6, 5.8e6, 0.5e6, 9.0e6), "Greenland"),
                ("world_zoom_south_asia.png", (6.0e6, 0.2e6, 9.5e6, 3.0e6), "South Asia: Sri Lanka"),
                ("world_zoom_australia.png", (10.0e6, -5.5e6, 18.0e6, -0.5e6), "Australia, New Zealand"),
            ]
            fp = D["runs"]["flow"]["pre_geoms"]
            zooms += [
                ("world_zoom_greenland_small.png", window_around(fp, [n.index("Greenland")], 6.0, 1.4),
                 "Around Greenland after the flow-based pre-scaling (scaled to 0.022 in length)"),
                ("world_zoom_antarctica_small.png", window_around(fp, [n.index("Antarctica")], 3.0, 1.4),
                 "Around Antarctica after the flow-based pre-scaling (scaled to 0.0027 in length)"),
            ]
        else:
            ak = window_around(C["geoms"], [n.index("Alaska")], 1.3, 1.4)
            zooms = [
                ("us_zoom_alaska.png", ak, "Alaska"),
                ("us_zoom_hawaii.png", window_around(C["geoms"], [n.index("Hawaii")], 2.2, 1.4), "Hawaii"),
                ("us_zoom_puerto_rico.png", window_around(C["geoms"], [n.index("Puerto Rico")], 3.0, 1.4), "Puerto Rico"),
                ("us_zoom_alaska_small.png", window_around(D["runs"]["flow"]["pre_geoms"], [n.index("Alaska")], 1.6, 1.4),
                 "Around Alaska after the flow-based pre-scaling (scaled to 0.117 in length)"),
            ]
        for fname, win, title in zooms:
            fig_zoom(D, fname, win, title)
    import sphere_case

    S = sphere_case.run(CACHE)
    results["sphere"] = sphere_case.measure(S, iou_similarity, elongation, inscribed)
    sphere_case.figures(S, HERE, draw, normalize, _best_angle)
    from synthetic import run_synthetic

    results["synthetic"] = run_synthetic(HERE)
    with open(HERE / "measurements.json", "w") as f:
        json.dump(results, f, indent=1, default=float)


if __name__ == "__main__":
    main()
