"""Figures of the report on compact_coverage.

uv run --project <carto-flow checkout with carto_flow.compaction> python figures.py [name ...]
Needs ../surface-tension-prototype/v2/data/cases.pkl (test maps) and ../surface-tension-prototype/v4/data
(prototype results).
"""

import pickle
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from shapely.geometry import box

HERE = Path(__file__).resolve().parent
PROTO = HERE.parent / "surface-tension-prototype"
sys.path.insert(0, str(PROTO / "v2"))
import experiment as E  # noqa: E402
import figures as F  # noqa: E402

from carto_flow.compaction import engine  # noqa: E402

FLOW = ["eq-s-america", "eq-asia", "eq-europe", "eq-africa", "pop-europe", "pop-us"]


def compact(geoms, targets=None, strength=0.3, coast=30.0, stickiness=1.0, split=False):
    g = np.asarray(geoms, dtype=object)
    t = shapely.area(g) if targets is None else np.asarray(targets, float) / np.sum(targets) * shapely.area(g).sum()
    t0 = time.perf_counter()
    r = engine.compact(list(g), t, strength, coast, stickiness, split)
    seconds = time.perf_counter() - t0
    err = np.abs(shapely.area(np.asarray(r.geometries, dtype=object)) / t - 1).max()
    return r.geometries, seconds, float(err)


def prototype(case):
    d = pickle.loads((PROTO / "v4" / "data" / f"res_{case}_rec2.pkl").read_bytes())
    return [shapely.from_wkb(b) for b in d["geoms"]]


def panel(ax, case, geoms, reference, title, marks=True):
    m = F.draw(ax, case, geoms, reference, title, marks=marks)
    print(f"  {case} | {title.replace(chr(10), ' ')} | compactness {m['ipq_mean']:.2f} lost {len(m['lost'])} "
          f"gained {len(m['gained'])} holes {m['holes']}", flush=True)


def grid(rows, cols, height, width=5.5):
    fig, axs = plt.subplots(rows, cols, figsize=(width * cols, height * rows))
    return fig, np.atleast_2d(axs)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(HERE / name, dpi=65)
    plt.close(fig)


def port():
    for page, cases in enumerate((FLOW[:3], FLOW[3:]), 1):
        fig, axs = grid(3, 3, 6.0)
        for row, case in zip(axs, cases):
            flow = E.geoms_of(case, "flow")
            panel(row[0], case, flow, flow, f"{E.CASES[case]['title']}: flow cartogram", marks=False)
            panel(row[1], case, prototype(case), flow, "prototype")
            out, seconds, err = compact(flow, E.CASES[case]["values"])
            panel(row[2], case, out, flow, f"compact_coverage, {seconds:.0f} s, area error {err:.1e}")
        save(fig, f"flow_cartograms_{page}.png")


def inputs():
    cases = ["eq-s-america", "eq-africa", "pop-europe", "pop-us"]
    fig, axs = grid(len(cases), 3, 6.0)
    for row, case in zip(axs, cases):
        inp = E.geoms_of(case, "input")
        panel(row[0], case, inp, inp, f"{E.CASES[case]['title']}: input map", marks=False)
        for ax, s in zip(row[1:], (0.3, 0.95)):
            out, seconds, err = compact(inp, strength=s)
            panel(ax, case, out, inp, f"areas unchanged, strength={s}, {seconds:.0f} s")
    save(fig, "input_maps.png")


def settings():
    for case, height in (("eq-s-america", 6.0), ("pop-us", 4.6)):
        inp = E.geoms_of(case, "input")
        ss, mus = [0.05, 0.3, 0.95], [0.0, 30.0, 300.0]
        fig, axs = grid(len(mus), len(ss), height)
        for row, mu in zip(axs, mus):
            for ax, s in zip(row, ss):
                out, _, _ = compact(inp, strength=s, coast=mu)
                panel(ax, case, out, inp, f"strength={s}, coast_weight={mu:g}")
        save(fig, f"settings_{case}.png")


def thin_arms():
    inp = E.geoms_of("pop-us", "input")
    original = engine.find_tips
    settings_ = [(0.05, 30.0), (0.3, 300.0), (0.3, 30.0)]
    fig, axs = grid(len(settings_), 3, 4.6)
    for row, (s, mu) in zip(axs, settings_):
        panel(row[0], "pop-us", inp, inp, "input", marks=False)
        for ax, threshold, label in ((row[1], 0.7, "as in this PR"), (row[2], 0.0, "without the thin-arm test")):
            engine.find_tips = lambda p, X, t=threshold: original(p, X, t)
            out, _, _ = compact(inp, strength=s, coast=mu)
            panel(ax, "pop-us", out, inp, f"strength={s}, coast_weight={mu:g}: {label}")
    engine.find_tips = original
    save(fig, "thin_arms_gentle.png")


def targets():
    cases = [("pop-us", 4.6), ("eq-s-america", 6.0)]
    steps = [0.02, 0.1, 0.2, 0.6]
    for case, height in cases:
        inp = E.geoms_of(case, "input")
        area = shapely.area(np.asarray(inp, dtype=object))
        value = np.asarray(E.CASES[case]["values"], float)
        value = value / value.sum() * area.sum()
        fig, axs = grid(1, len(steps), height)
        for ax, step in zip(axs[0], steps):
            wanted = area ** (1 - step) * value**step
            wanted *= area.sum() / wanted.sum()
            factor = np.maximum(wanted / area, area / wanted).max()
            out, _, err = compact(inp, wanted)
            panel(ax, case, out, inp, f"target_areas up to {factor:.2f}x off, area error {err:.1e}")
        save(fig, f"target_areas_{case}.png")


def straight_borders():
    """Arcs with fewer source vertices than the mesh spacing asks for: the prototype did not densify them."""
    import importlib.util

    sys.path.insert(0, str(PROTO / "v4"))
    import st4

    square = [box(0, 0, 1000, 1000)]
    bar = [box(0, 0, 3000, 500)]
    inp = E.geoms_of("pop-europe", "input")
    fig, axs = grid(3, 3, 5.0)
    for row, geoms, label in ((axs[0], square, "square"), (axs[1], bar, "bar")):
        area = shapely.area(np.asarray(geoms, dtype=object))
        results = [("input", geoms),
                   ("prototype, strength 1, no coast pull", st4.run(geoms, area, lam=1.0, s=1.0, mu=0.0, spike=0.7)[0]),
                   ("compact_coverage, same", compact(geoms, strength=1.0, coast=0.0)[0])]
        for ax, (title, shapes) in zip(row, results):
            for g in shapes:
                ax.plot(*g.exterior.xy, "k")
            ax.set_aspect("equal")
            ax.axis("off")
            ax.set_title(f"{label}: {title}", fontsize=9)
    own = shapely.area(np.asarray(inp, dtype=object))
    old = st4.run(inp, own, **dict(E.BASE, lam=1.0, fast=("solve", "assemble", "energy", "order"), stall_stop=True,
                                   solver=dict(move_stop=(30, 0.1, 95, True))))[0]
    panel(axs[2][0], "pop-europe", inp, inp, "Europe input", marks=False)
    panel(axs[2][1], "pop-europe", old, inp, "prototype")
    panel(axs[2][2], "pop-europe", compact(inp)[0], inp, "compact_coverage")
    save(fig, "straight_borders.png")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["port", "inputs", "settings", "thin_arms", "targets", "straight_borders"]:
        print(name, flush=True)
        globals()[name]()
