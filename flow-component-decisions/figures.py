"""Figures of both decisions, from the records in results/."""
import math
import pathlib
import pickle
import sys

import numpy as np
import shapely

from common import HERE, RESULTS, draw, note, plt, projector, rules, cases, from_plane, sphere_case, flat_case, RADIUS

OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)


def load(domain, case, grid, form, rule="attach"):
    name = f"{domain}_{case.replace('shapes:', '').replace(' ', '-').replace(':', '-')}_{grid}_{form or 'plain'}_{rule if form else 'none'}"
    path = RESULTS / f"{name}.pkl"
    return pickle.load(open(path, "rb")) if path.exists() else None


def bounds(geoms):
    x0, y0, x1, y1 = shapely.total_bounds(np.array(geoms, dtype=object))
    return x0, y0, x1, y1


def grid_figure(rows, columns, path, widths=4.6):
    """rows: (label, domain, records per column, marked polygon indices or None)."""
    ratios, projections = [], []
    for _, domain, records, _ in rows:
        sphere = domain == "sphere"
        inp = records[0]["input"]
        project = projector(inp, sphere)
        projections.append(project)
        everything = [project(g) for r in records if r.get("out") is not None for g in r["out"]] + [project(g) for g in inp]
        x0, y0, x1, y1 = bounds(everything)
        margin = 0.025 * max(x1 - x0, y1 - y0)  # room for the markers
        x0, y0, x1, y1 = x0 - margin, y0 - margin, x1 + margin, y1 + margin
        ratios.append((min(max((y1 - y0) / (x1 - x0), 0.35), 1.4), (x0, x1, y0, y1)))
    heights = [a * widths + 0.6 for a, _ in ratios]
    fig, axes = plt.subplots(len(rows), len(columns), figsize=(widths * len(columns), sum(heights)), squeeze=False,
                             constrained_layout=True, gridspec_kw=dict(height_ratios=heights))
    for i, (label, domain, records, marked) in enumerate(rows):
        project, (_, extent) = projections[i], ratios[i]
        for j, (column, r) in enumerate(zip(columns, records)):
            ax = axes[i, j]
            geoms = r["input"] if column == "input" else r.get("out")
            if geoms is None:
                ax.set_title(f"{column}: failed", fontsize=9)
                ax.axis("off")
                continue
            title = f"{label}: input" if column == "input" else f"{column}: {note(r)}"
            draw(ax, geoms, title, project, extent=extent)
            if marked is not None:
                parts = shapely.get_parts(np.array(geoms, dtype=object))
                for k in marked:
                    if k < len(parts):
                        c = project(parts[k].representative_point())
                        ax.plot(c.x, c.y, "o", ms=8, mfc="none", mec="red", mew=0.7)
    fig.savefig(path, dpi=85)
    plt.close(fig)
    print(path.name, flush=True)


# --- decision 1: the solver input -------------------------------------------------------------------------------------


def input_rows(domain, specs):
    rows = []
    for label, case, grid in specs:
        records = [load(domain, case, grid, None), load(domain, case, grid, "log"), load(domain, case, grid, "ratio")]
        if all(records):
            rows.append((label, domain, [records[0], *records], None))
    return rows


def decision_input():
    columns = ["input", "plain", "log input", "ratio input"]
    fix = lambda rows: [(l, d, [r[0], r[1], r[2], r[3]], m) for l, d, r, m in rows]
    for name, specs in (
        ("input_counties", [(f"{t}, 1024", c, 1024) for t, c in (("New England", "newengland"),
                            ("Washington and Oregon", "pacificnw"), ("Michigan and Wisconsin", "greatlakes"))]),
        ("input_world", [("world, 512", "world", 512), ("world, 256", "world", 256)]),
        ("input_us", [("US states, 512", "us", 512), ("US states, 256", "us", 256)]),
        ("input_regions", [("Alaska boroughs, 512", "alaska", 512), ("Caribbean, 512", "caribbean", 512),
                           ("South-East Asia, 512", "seasia", 512)]),
        ("input_shapes", [(c, f"shapes:{c}", 512) for c in ("island in a bay", "nested", "interlocking combs",
                          "two squares 0.01 apart", "island string", "one region with value 0")]),
    ):
        rows = input_rows("sphere", specs)
        if rows:
            grid_figure(fix(rows), columns, OUT / f"{name}.png")


# --- decision 2: the island rule --------------------------------------------------------------------------------------

LABELS = {"attach": "attach (implemented)", "own": "own component", 0.08: "within 0.08 sqrt(A)",
          0.163: "within 0.163 sqrt(A)", "near": "own, and split if nearer"}


def marked_pieces(domain, case):
    geoms = (sphere_case if domain == "sphere" else flat_case)(case)[0]
    found = rules.pieces(geoms, RADIUS if domain == "sphere" else None)[0]
    return [int(k) for members, *_ in found for k in members]


def island_rows(specs):
    rows = []
    for label, domain, case, grid, form in specs:
        records = [load(domain, case, grid, form, rule) for rule in LABELS]
        if all(records):
            rows.append((label, domain, [records[0], *records], marked_pieces(domain, case)))
    return rows


def decision_islands():
    columns = ["input", *LABELS.values()]
    for name, specs in (
        ("islands_hawaii", [("Hawaii counties, 256", "flat", "hawaii", 256, "ratio"),
                            ("Hawaii counties, 512", "flat", "hawaii", 512, "ratio")]),
        ("islands_world_flat", [("world flat, 512", "flat", "world", 512, "ratio"),
                                ("world flat, 256", "flat", "world", 256, "ratio"),
                                ("world flat, 256, log", "flat", "world", 256, "log")]),
        ("islands_world_sphere", [("world sphere, 512", "sphere", "world", 512, "ratio"),
                                  ("world sphere, 256", "sphere", "world", 256, "ratio")]),
        ("islands_us", [("US states flat, 512", "flat", "us", 512, "ratio"), ("US states flat, 256", "flat", "us", 256, "ratio"),
                        ("US states sphere, 512", "sphere", "us", 512, "ratio"), ("US states sphere, 256", "sphere", "us", 256, "ratio")]),
        ("islands_groups", [("Caribbean, 512", "flat", "caribbean", 512, "ratio"),
                            ("South-East Asia, 512", "flat", "seasia", 512, "ratio")]),
        ("islands_counties", [("Alaska boroughs, 512", "flat", "alaska", 512, "ratio"),
                              ("Michigan and Wisconsin, 512", "flat", "greatlakes", 512, "ratio"),
                              ("New England, 512", "flat", "newengland", 512, "ratio"),
                              ("Washington and Oregon, 512", "flat", "pacificnw", 512, "ratio")]),
        ("islands_synthetic", [(f"piece at {d}", "flat", f"islet:{d}:0.08", 512, "ratio") for d in (2, 10, 40)]),
    ):
        rows = island_rows(specs)
        if rows:
            grid_figure(rows, columns, OUT / f"{name}.png", widths=4.2)


def bering():
    """The strait, sphere world: input and every rule."""
    records = [load("sphere", "world", 512, "ratio", rule) for rule in LABELS]
    if not all(records):
        return
    names = None
    from run_sphere_outline import load as so_load
    names = so_load("world")[0]
    color = {names.index("Russia"): "#17becf", names.index("United States of America"): "#2ca02c",
             names.index("Canada"): "#bcbd22"}
    fig, axes = plt.subplots(3, 3, figsize=(21, 12), constrained_layout=True)
    plain = load("sphere", "world", 512, None)
    without = pickle.load(open(RESULTS / "bering_without_island.pkl", "rb"))
    panels = [("input", records[0]["input"])] + [(f"{LABELS[k]}", r["out"]) for k, r in zip(LABELS, records)]
    panels += [("plain sphere mode", plain["out"]), ("own component, island removed from input", without["out"])]
    for ax in axes.ravel()[len(panels):]:
        ax.axis("off")
    for ax, (title, geoms) in zip(axes.ravel(), panels):
        for i, g in enumerate(geoms):
            for p in shapely.get_parts(g):
                q = shapely.transform(p, lambda c: np.column_stack([np.mod(c[:, 0], 360), c[:, 1]]))
                if q.bounds[2] - q.bounds[0] > 180:
                    continue
                ax.fill(*q.exterior.xy, facecolor=color.get(i, "#cccccc"), edgecolor="black", linewidth=0.3)
        ax.set_xlim(140, 250)
        ax.set_ylim(40, 82)
        ax.set_aspect("equal")
        ax.set_title(f"{title} (Russia teal, US green, Canada olive)", fontsize=10)
    fig.savefig(OUT / "bering.png", dpi=80)
    plt.close(fig)
    print("bering.png")


if __name__ == "__main__":
    if "input" in sys.argv:
        decision_input()
    if "islands" in sys.argv:
        decision_islands()
    if "bering" in sys.argv:
        bering()
