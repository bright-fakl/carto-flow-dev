"""Figures and measurements of the designed-density study.

Compares four variants on the world (Mollweide), the US states and synthetic shapes:
the normal morph, the blended-scaling pre-scaling of ../flow-prescale-study followed by the normal morph, the
designed density inside the morph, and both together.

Run from a carto-flow checkout: uv run python run_study.py <case>... (world, us, synthetic, fields, report).
Morph results are cached in $STUDY_CACHE.
"""

from __future__ import annotations

import json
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

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "flow-prescale-study")]
import make_figures as M  # measures and drawing of the pre-scaling study
from designed_density import DesignedDensity
from prescale_flow import flow_prescale

from carto_flow.flow_cartogram import MorphOptions
from carto_flow.flow_cartogram.algorithm import morph_geometries
from carto_flow.flow_cartogram.grid import Grid
from carto_flow.flow_cartogram.velocity import VelocityComputerFFTW
from carto_flow.geo_utils import densify_coverage
from carto_flow.geo_utils.prescale import compute_connected_components

warnings.filterwarnings("ignore", category=UserWarning)
# the designed density leaves some polygons invalid; repair them before the shape measures
_normalize = M.normalize


def _polygons(g):
    parts = shapely.get_parts(shapely.get_parts(shapely.set_precision(shapely.make_valid(_normalize(g)), 1e-6)))
    return shapely.multipolygons(parts[shapely.get_type_id(parts) == 3])


M.normalize = _polygons
CACHE = Path(os.environ.get("STUDY_CACHE", "/tmp/designed-density-cache"))
CACHE.mkdir(parents=True, exist_ok=True)

VARIANTS = ["normal", "blend", "designed", "both"]
N_ITER = 3000  # the default 500 is too few for the designed density; the same limit for every variant
LABEL = {
    "normal": "normal morph",
    "blend": "blended scaling (pre-scaling) + morph",
    "designed": "designed density",
    "both": "both",
}


def run(geoms, values, comps, variant):
    target = values.sum() / sum(g.area for g in geoms)
    mod = DesignedDensity() if variant in ("designed", "both") else None
    start = list(geoms)
    t0 = time.perf_counter()
    if variant in ("blend", "both"):
        start = flow_prescale(geoms, values, comps).geometries
    cg = morph_geometries(
        start, values, target_density=target, options=MorphOptions(show_progress=False, density_mod=mod, n_iter=N_ITER)
    )
    err = cg.get_errors()
    end = list(cg.get_geometry())
    return dict(
        end=end,
        seconds=time.perf_counter() - t0,
        iterations=int(cg.niterations),
        status=cg.status.name,
        mean_err=float(err.mean_error_pct),
        max_err=float(err.max_error_pct),
        invalid=int((~shapely.is_valid(np.asarray(end, dtype=object))).sum()),
        overlap=M.overlap(end)[0],
    )


def synthetic_cases():
    t = np.linspace(0, 2 * np.pi, 240, endpoint=False)

    def ellipse(a, b, x=0.0, y=0.0):
        return shapely.Polygon(np.c_[x + a * np.cos(t), y + b * np.sin(t)])

    def dense(*polys):
        return [shapely.segmentize(p, 8.0) for p in polys]

    lone = dense(ellipse(300, 100), shapely.box(-150, 320, 150, 620))
    whole = ellipse(300, 100)
    halves = dense(
        whole.intersection(shapely.box(-400, -200, 0, 200)),
        whole.intersection(shapely.box(0, -200, 400, 200)),
        shapely.box(-150, 320, 150, 620),
    )
    close = dense(ellipse(300, 100), shapely.box(-150, 130, 150, 430))
    cases = {
        "ellipse, low value": (lone, [0.1, 2.0]),
        "ellipse of two regions": (halves, [0.02, 0.4, 2.0]),
        "close neighbor": (close, [0.1, 2.0]),
    }
    return {k: (g, np.array([v * p.area for v, p in zip(vals, g)])) for k, (g, vals) in cases.items()}


def compute(case):
    out = {}
    if case == "synthetic":
        for name, (geoms, values) in synthetic_cases().items():
            _, comps = compute_connected_components(geoms)
            out[name] = dict(geoms=geoms, values=values, comps=comps, runs={})
            for v in VARIANTS:
                out[name]["runs"][v] = run(geoms, values, comps, v)
                print(name, v, summary(out[name]["runs"][v]), flush=True)
    else:
        C = M.load_case(case)
        out = dict(C=C, runs={})
        for v in VARIANTS:
            out["runs"][v] = run(C["geoms"], C["values"], C["comps"], v)
            print(case, v, summary(out["runs"][v]), flush=True)
    with open(CACHE / f"{case}.pkl", "wb") as f:
        pickle.dump(out, f)


def summary(r):
    return {k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k != "end"}


def load(case):
    with open(CACHE / f"{case}.pkl", "rb") as f:
        return pickle.load(f)


def colors_of(n, comps):
    palette = ["#c9d6e8", "#e8d3c9", "#d3e8c9", "#e0c9e8", "#e8e3c9", "#c9e8e3"]
    out = [palette[0]] * n
    for k, comp in enumerate(sorted(comps, key=len, reverse=True)[1:]):
        for i in comp:
            out[i] = palette[1 + k % 5]
    return out


def panel(ax, geoms, colors, title, lw=0.2):
    M.draw(ax, geoms, colors, lw=lw)
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])


def figure_overview(case):
    D = load(case)
    C = D["C"]
    colors = colors_of(len(C["geoms"]), C["comps"])
    sets = [("input", C["geoms"])] + [(LABEL[v], D["runs"][v]["end"]) for v in VARIANTS]
    bounds = shapely.total_bounds(np.asarray([g for _, s in sets for g in s], dtype=object))
    fig, ax = plt.subplots(3, 2, figsize=(15, 13 if case == "world" else 15))
    for a, (title, geoms) in zip(ax.flat, sets):
        panel(a, geoms, colors, title)
        a.set_xlim(bounds[0], bounds[2])
        a.set_ylim(bounds[1], bounds[3])
    ax.flat[-1].axis("off")
    plt.tight_layout()
    plt.savefig(HERE / f"{case}_overview.png", dpi=130)
    plt.close()


def figure_shapes(case):
    D = load(case)
    C = D["C"]
    rows = C["shapes"]
    fig, ax = plt.subplots(len(rows), 4, figsize=(14, 2.9 * len(rows)))
    measures = {}
    for r, (label, regions, part) in enumerate(rows):
        base = M.shape_of(C["geoms"], regions, part)
        ref = M.normalize(base)
        measures[label] = {"input": dict(elong=M.elongation(base), inscribed=M.inscribed(base))}
        for c, v in enumerate(VARIANTS):
            end = D["runs"][v]["end"]
            if part is not None and part >= len(getattr(end[regions[0]], "geoms", [end[regions[0]]])):
                ax[r, c].axis("off")
                continue
            now = M.shape_of(end, regions, part)
            m = dict(iou=M.iou_similarity(base, now), elong=M.elongation(now), inscribed=M.inscribed(now))
            measures[label][v] = m
            fitted = shapely.affinity.rotate(M.normalize(now), M._best_angle(base, now), origin=(0, 0))
            a = ax[r, c]
            for poly in getattr(ref, "geoms", [ref]):
                a.fill(*poly.exterior.xy, color="#dddddd")
            for poly in getattr(fitted, "geoms", [fitted]):
                a.plot(*poly.exterior.xy, color="#1f4e99", lw=0.7)
            a.set_aspect("equal")
            a.set_xticks([])
            a.set_yticks([])
            a.set_title(f"{LABEL[v] if r == 0 else ''}\nmatch {m['iou']:.2f}, elongation {m['elong']:.1f}", fontsize=8)
            if c == 0:
                a.set_ylabel(label, fontsize=9)
    plt.tight_layout()
    plt.savefig(HERE / f"{case}_shapes.png", dpi=110)
    plt.close()
    return measures


def figure_synthetic():
    D = load("synthetic")
    fig, ax = plt.subplots(len(D), 6, figsize=(20, 3.6 * len(D)))
    colors = ["#8fb0dd", "#dda98f", "#a8d396"]
    for r, (name, d) in enumerate(D.items()):
        pre = flow_prescale(d["geoms"], d["values"], d["comps"]).geometries
        cols = [("input", d["geoms"], None), ("pre-scaling only\n(a group acts as one)", pre, None)]
        cols += [(LABEL[v], d["runs"][v]["end"], v) for v in ("normal", "blend", "designed", "both")]
        bounds = shapely.total_bounds(np.asarray([g for _, s, _ in cols for g in s], dtype=object))
        for c, (title, geoms, v) in enumerate(cols):
            extra = "" if v is None else f"\nmax error {d['runs'][v]['max_err']:.0f}%"
            panel(ax[r, c], geoms, colors[: len(geoms)], f"{title}{extra}", lw=0.6)
            ax[r, c].set_xlim(bounds[0], bounds[2])
            ax[r, c].set_ylim(bounds[1], bounds[3])
            if c == 0:
                ax[r, c].set_ylabel(name, fontsize=10)
    plt.tight_layout()
    plt.savefig(HERE / "synthetic.png", dpi=110)
    plt.close()


def figure_fields():
    """The velocity of both ideas and of the normal solver for a low ellipse next to a high square."""
    geoms, values = synthetic_cases()["close neighbor"]
    grid = Grid((-520, -340, 520, 700), 256)
    X, Y = grid.X, grid.Y
    masks = [shapely.contains_xy(g, X, Y) for g in geoms]
    areas = np.array([g.area for g in geoms])
    mean = values.sum() / areas.sum()
    rho = np.full(X.shape, mean)
    mask = -np.ones(X.shape, dtype=int)
    for k, inside in enumerate(masks):
        rho[inside] = values[k] / areas[k]
        mask[inside] = k
    computer = VelocityComputerFFTW(grid)
    normal = [u.copy() for u in computer.compute(rho)]
    designed_rho = DesignedDensity()(rho, grid, mask, mean)
    designed = [u.copy() for u in computer.compute(designed_rho)]

    # blended scaling fields: every body scales about its center; the water takes a distance-weighted blend
    rates = (values / areas - mean) / mean / 2
    centers = [np.array(g.centroid.coords[0]) for g in geoms]
    pts = shapely.points(X.ravel(), Y.ravel())
    dist = np.array([np.maximum(shapely.distance(pts, g), 1e-9).reshape(X.shape) for g in geoms])
    fields = [np.stack([r * (X - c[0]), r * (Y - c[1])]) for r, c in zip(rates, centers)]
    weight = dist**-2.0
    blend = sum(w * f for w, f in zip(weight, fields)) / weight.sum(0)
    fade = sum((a / np.pi) / d**2 for a, d in zip(areas, dist))
    blend *= fade / (1 + fade)
    for k, inside in enumerate(masks):
        blend[:, inside] = fields[k][:, inside]

    fig, ax = plt.subplots(1, 3, figsize=(16, 5.6))
    step = 9
    s = (slice(None, None, step), slice(None, None, step))
    for a, (title, (u, v)) in zip(
        ax, [("normal solver", normal), ("blended scaling fields", blend), ("designed density + solver", designed)]
    ):
        scale = np.hypot(u, v)[mask >= 0].max() * 12
        a.quiver(X[s], Y[s], u[s], v[s], (mask >= 0)[s], cmap="coolwarm", clim=(-0.2, 1.2), scale=scale, width=0.003)
        for g in geoms:
            a.plot(*g.exterior.xy, "k", lw=1)
        a.set(title=title, xlim=(-460, 460), ylim=(-260, 560), aspect="equal", xticks=[], yticks=[])
    plt.tight_layout()
    plt.savefig(HERE / "fields.png", dpi=120)
    plt.close()

    fig, ax = plt.subplots(1, 2, figsize=(11, 5))
    for a, (title, field) in zip(ax, [("density of the input", rho), ("designed density", designed_rho)]):
        lim = np.abs(rho - mean).max() * 1.5
        a.imshow(field, extent=grid.bounds, origin="lower", cmap="RdBu_r", vmin=mean - lim, vmax=mean + lim)
        for g in geoms:
            a.plot(*g.exterior.xy, "k", lw=0.6)
        a.set(title=title, xlim=(-460, 460), ylim=(-260, 560), xticks=[], yticks=[])
    plt.tight_layout()
    plt.savefig(HERE / "densities.png", dpi=120)
    plt.close()


def report():
    measures = {}
    for case in ("world", "us"):
        figure_overview(case)
        measures[case] = dict(shapes=figure_shapes(case))
        measures[case]["runs"] = {v: summary(r) for v, r in load(case)["runs"].items()}
    figure_synthetic()
    measures["synthetic"] = {n: {v: summary(r) for v, r in d["runs"].items()} for n, d in load("synthetic").items()}
    (HERE / "measurements.json").write_text(json.dumps(measures, indent=1))


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        if arg == "report":
            report()
        elif arg == "fields":
            figure_fields()
        else:
            compute(arg)
