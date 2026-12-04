"""Island placement before (027f5f3: push away from obstacles) and after (search for the nearest free position).

uv run --project <carto-flow checkout at the new state> python islands.py <file with the old islands module>
"""

import importlib.util
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "surface-tension-prototype" / "v2"))
import experiment as E  # noqa: E402

from carto_flow.compaction import engine, islands  # noqa: E402

spec = importlib.util.spec_from_file_location("islands_old", sys.argv[1])
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)

store = {}


def spy(mesh, X, anchor, original):
    store.update(mesh=mesh, X=X, anchor=anchor, original=original)
    return islands.assemble(mesh, X, anchor, original)


engine.assemble = spy


def measure(module):
    t = time.perf_counter()
    geoms = module.assemble(store["mesh"], store["X"], store["anchor"], store["original"])
    seconds = time.perf_counter() - t
    mesh, X, anchor = store["mesh"], store["X"], store["anchor"]
    scale = np.sqrt(shapely.area(np.asarray(geoms, dtype=object)).mean())
    moved = []
    for region, polygon in mesh.islands:
        c = np.asarray(polygon.representative_point().coords)[0]
        v = int(np.argmin(np.sum((anchor - c) ** 2, axis=1)))
        target = shapely.affinity.translate(polygon, *(X[v] - anchor[v]))
        parts = [p for p in shapely.get_parts(geoms[region]) if abs(p.area - polygon.area) <= 1e-6 * polygon.area + 1e-9]
        if parts:
            moved.append(min(p.centroid.distance(target.centroid) for p in parts) / scale)
    g = np.asarray(geoms, dtype=object)
    u = shapely.union_all(g)
    holes = sum(len(p.interiors) for p in shapely.get_parts(u))
    overlap = (shapely.area(g).sum() - u.area) / shapely.area(g).sum()
    return geoms, (f"{seconds:.1f} s, holes {holes}, overlap {overlap:.1e}, island shift from target: mean "
                   f"{np.mean(moved):.3f}, max {np.max(moved):.3f} region widths")


cases = ["pop-us"]
fig, axs = plt.subplots(len(cases), 3, figsize=(18, 7 * len(cases)), squeeze=False)
for row, case in zip(axs, cases):
    store.clear()
    flow = E.geoms_of(case, "flow")
    v = np.asarray(E.CASES[case]["values"], float)
    area = shapely.area(np.asarray(flow, dtype=object))
    engine.compact(flow, v / v.sum() * area.sum(), 0.3, 30.0, 1.0, False)
    if not store["mesh"].islands:
        print(case, "no islands")
        for ax in row:
            ax.axis("off")
        continue
    biggest = max((r for r, _ in store["mesh"].islands), key=[r for r, _ in store["mesh"].islands].count)
    results = []
    for module, label in ((old, "before"), (islands, "after")):
        geoms, text = measure(module)
        print(case, label, len(store["mesh"].islands), "islands:", text, flush=True)
        results.append((geoms, f"{E.CASES[case]['title']}, {label}\n{text}"))
    mine = shapely.union_all([p for r, p in store["mesh"].islands if r == biggest])
    placed = results[1][0][biggest]
    pts = [p for p in shapely.get_parts(placed) if p.area < 0.01 * placed.area]
    x0, y0, x1, y1 = shapely.union_all(pts).bounds
    w = 0.7 * max(x1 - x0, y1 - y0)
    for ax, (geoms, title), zoom in ((row[0], results[1], False), (row[1], results[0], True), (row[2], results[1], True)):
        for i, g in enumerate(geoms):
            for p in shapely.get_parts(g):
                ax.fill(*p.exterior.xy, fc=E.CASES[case]["colors"][i], ec="k", lw=0.3)
        ax.set_aspect("equal")
        ax.set_xticks([])
        ax.set_yticks([])
        if zoom:
            ax.set_xlim((x0 + x1) / 2 - w, (x0 + x1) / 2 + w)
            ax.set_ylim((y0 + y1) / 2 - w, (y0 + y1) / 2 + w)
            ax.set_title(title + " (zoom)", fontsize=9)
        else:
            ax.set_title(f"{E.CASES[case]['title']}: whole map, after", fontsize=9)
fig.tight_layout()
fig.savefig(HERE / "islands.png", dpi=70)
