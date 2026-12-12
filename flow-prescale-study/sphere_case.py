# The world on the sphere (MorphOptions(domain="sphere")): no pre-scaling, today's pre-scaling (shrinks only), the
# flow-based pre-scaling shrinking only and with growth; each followed by the sphere morph. Called by
# make_figures.py; writes sphere_overview.png and sphere_shapes.png.
from __future__ import annotations

import math
import os
import pickle
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import shapely

from carto_flow.data import load_world
from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.algorithm import morph_geometries
from carto_flow.flow_cartogram.sphere import RADIUS, to_plane
from carto_flow.flow_cartogram.sphere_prescale import _components, prescale_sphere
from carto_flow.flow_cartogram.sphere_rings import SphereRings, _unit
from sphere_flow import sphere_flow_prescale

VARS = ["none", "today", "flow_shrink", "flow_grow"]
LABEL = {"none": "no pre-scaling", "today": "today's pre-scaling (shrinks only)",
         "flow_shrink": "flow-based, shrink only", "flow_grow": "flow-based, with growth"}
SHAPES = ["Antarctica", "Greenland", "Australia", "Russia", "Canada", "Japan", "Taiwan"]


def run(cache_dir):
    cache = Path(cache_dir) / "sphere.pkl"
    if cache.exists() and not os.environ.get("RERUN_SPHERE"):
        return pickle.load(open(cache, "rb"))
    w = to_plane(load_world())
    geoms = list(w.geometry)
    values = w.pop_est.values.astype(float)
    names = list(w.name.values)
    comps = _components(geoms, len(geoms))
    rings = SphereRings(geoms)
    density = values.sum() / rings.compute_areas().sum()
    opts = MorphOptions(domain="sphere", show_progress=False)
    out = dict(geoms=geoms, names=names, comps=comps, values=values, runs={})
    for v in VARS:
        t0 = time.perf_counter()
        info = None
        if v == "none":
            pre, pre_s = geoms, 0.0
            cg = morph_geometries(geoms, values, options=opts)
        elif v == "today":
            r2 = SphereRings(geoms)
            prescale_sphere(r2, geoms, values, density)
            pre = r2.geometries()
            pre_s = time.perf_counter() - t0
            t0 = time.perf_counter()
            cg = morph_geometries(geoms, values, options=MorphOptions(domain="sphere", show_progress=False,
                                                                      prescale_components=True))
        else:
            res = sphere_flow_prescale(geoms, values, comps, grow=(v == "flow_grow"))
            pre, pre_s = res["geometries"], res["seconds"]
            info = {k: res[k] for k in ("scale", "target_scale", "n_substeps", "n_constraints_max", "max_violation",
                                        "min_gap_ratio", "shift_km", "spin_deg")}
            cg = morph_geometries(pre, values, target_density=density, options=opts)
        e = cg.get_errors()
        out["runs"][v] = dict(pre=list(pre), end=list(cg.get_geometry()), pre_seconds=pre_s,
                              total_seconds=pre_s + time.perf_counter() - t0, iterations=int(cg.niterations),
                              status=cg.status.name, mean_err=float(e.mean_error_pct), max_err=float(e.max_error_pct),
                              info=info)
    pickle.dump(out, open(cache, "wb"))
    return out


def laea(geom_plane):
    """A region of the sphere plane as a polygon in the azimuthal equal-area projection about its own center."""
    rings = SphereRings([geom_plane])
    p = _unit(rings.coords)
    c = p.mean(0)
    c /= np.linalg.norm(c)
    e1 = np.cross(c, [0.0, 0.0, 1.0]) if abs(c[2]) < 0.9 else np.cross(c, [1.0, 0.0, 0.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(c, e1)
    polys = []
    for r in range(len(rings.ring_off) - 1):
        q = p[rings.ring_off[r]:rings.ring_off[r + 1]]
        t = np.arccos(np.clip(q @ c, -1, 1))
        k = 2 * np.sin(t / 2) / np.maximum(np.sin(t), 1e-15)
        xy = np.column_stack([(q @ e1) * k, (q @ e2) * k]) * RADIUS
        polys.append((bool(rings.exterior[r]), xy))
    out = []
    for ext, xy in polys:
        if ext:
            out.append(shapely.Polygon(xy))
    g = shapely.union_all([shapely.make_valid(o) for o in out])
    for ext, xy in polys:
        if not ext:
            g = g.difference(shapely.make_valid(shapely.Polygon(xy)))
    return g


def overlap_plane(geoms):
    gs = [shapely.make_valid(g) for g in geoms]
    a, b = shapely.STRtree(gs).query(gs, predicate="intersects")
    keep = a < b
    arr = np.asarray(gs, dtype=object)
    inter = shapely.area(shapely.intersection(arr[a[keep]], arr[b[keep]]))
    total = sum(g.area for g in gs)
    return float(inter.sum() / total), int((inter > 1e-6 * total).sum())


def measure(S, iou_similarity, elongation, inscribed):
    names = S["names"]
    base = {n: laea(S["geoms"][names.index(n)]) for n in SHAPES}
    M = dict(input={n: dict(elong=elongation(b), inscribed=inscribed(b)) for n, b in base.items()}, variants={})
    M["input_overlap"] = overlap_plane(S["geoms"])
    for v in VARS:
        run = S["runs"][v]
        m = {k: run[k] for k in ("iterations", "status", "mean_err", "max_err", "pre_seconds", "total_seconds")}
        for stage in ("pre", "end"):
            m[f"{stage}_overlap"] = overlap_plane(run[stage])
            m[f"{stage}_shapes"] = {}
            for n in SHAPES:
                s = laea(run[stage][names.index(n)])
                m[f"{stage}_shapes"][n] = dict(iou=iou_similarity(base[n], s), elong=elongation(s),
                                               inscribed=inscribed(s), area_ratio=s.area / base[n].area)
        if run["info"] is not None:
            info = run["info"]
            comps = S["comps"]
            m["flow_info"] = dict(
                n_substeps=info["n_substeps"], n_constraints_max=info["n_constraints_max"],
                max_violation=info["max_violation"], min_gap_ratio=info["min_gap_ratio"],
                moved=[(names[comps[k][0]], float(info["scale"][k]), float(info["target_scale"][k]),
                        info["shift_km"][k], info["spin_deg"][k]) for k in range(len(comps)) if info["shift_km"][k] > 1])
        M["variants"][v] = m
    return M


def figures(S, here, draw, normalize, best_angle):
    names = S["names"]
    fig, axs = plt.subplots(2, 4, figsize=(22, 6.6))
    for c, v in enumerate(VARS):
        for r, stage in enumerate(("pre", "end")):
            ax = axs[r, c]
            gs = S["runs"][v][stage] if not (v == "none" and stage == "pre") else S["geoms"]
            draw(ax, gs, ["#c9d6e8"] * len(gs), lw=0.2)
            ax.set_xlim(-math.pi * RADIUS * 1.02, math.pi * RADIUS * 1.02)
            ax.set_ylim(-RADIUS * 1.02, RADIUS * 1.02)
            ax.set_title(("input" if (v == "none" and stage == "pre") else ("after pre-scaling: " if stage == "pre" else "end: ") + LABEL[v]), fontsize=10)
    fig.suptitle("World on the sphere, shown in the plane of the sphere domain (Lambert cylindrical equal-area)")
    fig.tight_layout()
    fig.savefig(here / "sphere_overview.png", dpi=100)
    plt.close(fig)
    cols = [(v, "pre") for v in VARS[1:]] + [(v, "end") for v in VARS]
    fig, axs = plt.subplots(len(SHAPES), len(cols), figsize=(2.6 * len(cols), 2.6 * len(SHAPES)))
    for r, n in enumerate(SHAPES):
        a = normalize(laea(S["geoms"][names.index(n)]))
        for c, (v, stage) in enumerate(cols):
            ax = axs[r, c]
            b = normalize(laea(S["runs"][v][stage][names.index(n)]))
            b = shapely.affinity.rotate(b, best_angle(a, b), origin=(0, 0))
            draw(ax, [a], ["#dddddd"], lw=0.0)
            draw(ax, [b], ["none"], lw=0.9, edge="#1f4e9c")
            ext = max(np.abs(shapely.total_bounds(np.asarray([a, b], dtype=object)))) * 1.05
            ax.set_xlim(-ext, ext)
            ax.set_ylim(-ext, ext)
            if r == 0:
                ax.set_title(("pre: " if stage == "pre" else "end: ") + LABEL[v], fontsize=8)
            if c == 0:
                ax.set_ylabel(n)
    fig.suptitle("Sphere: shapes in their own azimuthal equal-area projection, equal area, rotated to fit the input (gray)")
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(here / "sphere_shapes.png", dpi=90)
    plt.close(fig)
