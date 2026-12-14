"""The thread across the Bering Strait, with the blend as planned and with other landmasses fading by distance ratio.

``python make_figures.py sphere`` runs the sphere prototype (world, 512) with and without the weighting and draws
``sphere_world.png``. ``BLEND_POWER=0 python make_figures.py flat`` and the same with 2 run the flat library morph; the
second needs ``weighting.patch`` applied to carto-flow. ``python make_figures.py draw-flat`` draws ``flat.png``."""

import os
import pickle
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
RESULTS.mkdir(exist_ok=True)
COLORS = {"Russia": "#17becf", "United States of America": "#2ca02c", "Canada": "#bcbd22"}


def sphere():
    sys.path[:0] = [str(HERE), str(HERE.parent / "flow-component-decisions")]
    import carto_flow.geo_utils.components as components

    components._SMALL_WIDTH = 0.0  # the island rule is gone from the library; its small pieces are their own
    import common as C
    import gsphere_weighted

    C.gsphere = gsphere_weighted
    names, geoms, values = C.so.load("world")
    labels = C.rules.labels(geoms, "own", C.RADIUS)
    runs = {}
    for power in (0, 2):
        gsphere_weighted.POWER = power
        cart = C.sphere_run(geoms, values, 512, "ratio", labels)
        e = cart.get_errors()
        invalid = sum(not g.is_valid for g in cart.get_geometry())
        print(power, cart.status.name, e.max_error_pct, e.mean_error_pct, invalid)
        runs[power] = list(C.from_plane(list(cart.get_geometry())))

    fig, axes = plt.subplots(2, 3, figsize=(18, 9))
    panels = [("input", list(C.from_plane(geoms))), ("as planned", runs[0]), ("others fade by distance ratio", runs[2])]
    for column, (title, shapes) in enumerate(panels):
        for ax, extent in zip(axes[:, column], ((140, 250, 40, 82), (0, 360, -60, 85))):
            for name, g in zip(names, shapes):
                for part in shapely.get_parts(g):
                    xy = np.array(part.exterior.coords)
                    x = np.mod(xy[:, 0], 360)
                    if np.ptp(x) <= 180:
                        ax.fill(x, xy[:, 1], COLORS.get(name, "#ccc"), ec="#333", lw=0.3)
            ax.set_xlim(extent[:2])
            ax.set_ylim(extent[2:])
            ax.set_title(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(HERE / "sphere_world.png", dpi=100)


def _inputs():
    import importlib.util

    spec = importlib.util.spec_from_file_location("run", HERE.parent / "component-flow-enable-pr" / "run.py")
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    return run.load


CASES = (("world", 512, "world, 512"), ("world", 256, "world, 256"), ("seasia", 256, "South-East Asia, 256"))


def flat():
    from carto_flow.flow_cartogram import MorphOptions, morph_geometries

    load, power = _inputs(), os.environ.get("BLEND_POWER", "0")
    for case, grid, _ in CASES:
        g, v = load(case)
        options = MorphOptions(grid=grid, component_scaling="flow", show_progress=False, n_iter=2000)
        r = morph_geometries(g, v, options=options)
        e, out = r.get_errors(), list(r.get_geometry())
        note = f"{r.status.name.lower()}, max {e.max_error_pct:.3g}%, mean {e.mean_error_pct:.2g}%, "
        note += f"invalid {sum(not x.is_valid for x in out)}"
        print(case, grid, power, note)
        pickle.dump((out, note), open(RESULTS / f"{case}_{grid}_{power}.pkl", "wb"))


def draw_flat():
    load = _inputs()
    fig, axes = plt.subplots(len(CASES), 3, figsize=(16, 11))
    for row, (case, grid, name) in zip(axes, CASES):
        runs = [(load(case)[0], f"{name}: input")]
        for power, what in (("0", "as merged"), ("2", "with the weighting")):
            out, note = pickle.load(open(RESULTS / f"{case}_{grid}_{power}.pkl", "rb"))
            runs.append((out, f"{what}: {note}"))
        for ax, (shapes, title) in zip(row, runs):
            for g in shapes:
                for part in shapely.get_parts(g):
                    ax.fill(*part.exterior.xy, "#cfd8e3", ec="#333", lw=0.3)
            ax.set_title(title, fontsize=9)
            ax.set_aspect("equal")
            ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(HERE / "flat.png", dpi=120)


{"sphere": sphere, "flat": flat, "draw-flat": draw_flat}[sys.argv[1]]()
