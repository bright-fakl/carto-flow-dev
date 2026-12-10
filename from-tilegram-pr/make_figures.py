"""Figures and checks for the from_tilegram PR.

Run with the carto-flow checkout of the PR branch on the path:
    PYTHONPATH=<carto-flow>/src python make_figures.py
Writes fig_states.png, fig_external.png and checks.txt next to this script.
"""
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from carto_flow.data import load_us_states
from carto_flow.symbol_cartogram import SymbolCartogram, TileLayout, create_symbol_cartogram

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent
lines = []

gdf = load_us_states()
gdf = gdf[~gdf["postal"].isin(["AK", "HI"])].set_index("postal")
gdf["size"] = 1.0
fig, axes = plt.subplots(2, 2, figsize=(14, 8))
for row, tiling in zip(axes, ["hexagon", "triangle"]):
    computed = create_symbol_cartogram(gdf, layout=TileLayout(tiling=tiling), show_progress=False)
    document = json.loads(json.dumps(computed.to_tilegram()))
    loaded = SymbolCartogram.from_tilegram(document)
    for ax, cartogram, title in [(row[0], computed, "computed"), (row[1], loaded, "from_tilegram of its document")]:
        cartogram.plot(ax=ax, label=list(gdf.index[cartogram.symbols["original_index"]]), label_fontsize=6, edgecolor="white")
        ax.set_title(f"{tiling}: {title}")
    a, b = computed.layout_result.metrics.algorithm, loaded.layout_result.metrics.algorithm
    names = ["regions_correct", "n_split_groups", "n_stray_tiles", "n_pockets", "n_holes", "n_land_holes"]
    worst = max(x.symmetric_difference(y).area / x.area for x, y in zip(computed.symbols.geometry, loaded.symbols.geometry))
    lines.append(f"{tiling}: " + ", ".join(f"{n} {getattr(a, n)}/{getattr(b, n)}" for n in names))
    lines.append(f"{tiling}: largest symbol difference {worst:.1e} of its area")
fig.tight_layout()
fig.savefig(HERE / "fig_states.png", dpi=100)


def base(lattice, regions, assignment):
    return {"format": "tilegram", "version": "1.0", "lattice": lattice, "regions": regions, "assignment": assignment}


# Octagons and squares: two shapes with different neighbor counts, no window.
c = 1 - 1 / np.sqrt(2)
octagons = {
    "type": "periodic",
    "basis": [[2, 0], [0, 2]],
    "prototiles": [
        {
            "polygon": [[c, 0], [2 - c, 0], [2, c], [2, 2 - c], [2 - c, 2], [c, 2], [0, 2 - c], [0, c]],
            "center": [1, 1],
            "neighbors": [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [-1, 0, 1], [0, -1, 1], [-1, -1, 1]],
        },
        {"polygon": [[2, 2 - c], [2 + c, 2], [2, 2 + c], [2 - c, 2]], "center": [2, 2],
         "neighbors": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [1, 1, 0]]},
    ],
}
cells = [(i, j) for j in range(3) for i in range(3) if (i, j) != (1, 1)]
first = base(
    octagons,
    [{"id": "A"}, {"id": "B"}, {"id": "C", "scale": 0.7}],
    [[[i, j, 0], "A" if j == 0 else "B"] for i, j in cells] + [[[i, j, 1], "C"] for i in range(2) for j in range(2)],
)

# Explicit lattice: rectangles of different sizes.
rects = [(0, 0, 3, 2), (3, 0, 5, 2), (5, 0, 6, 2), (0, 2, 2, 4), (2, 2, 4, 3), (4, 2, 6, 4), (2, 3, 4, 4)]
explicit = {
    "type": "explicit",
    "tiles": [{"polygon": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], "center": [(x0 + x1) / 2, (y0 + y1) / 2]}
              for x0, y0, x1, y1 in rects],
    "edges": [[0, 1], [1, 2], [0, 3], [0, 4], [1, 4], [1, 5], [2, 5], [3, 4], [3, 6], [4, 6], [4, 5], [6, 5]],
}
second = base(explicit, [{"id": "north"}, {"id": "south"}, {"id": "east"}],
              [[0, "south"], [1, "south"], [3, "north"], [4, "north"], [6, "north"], [2, "east"], [5, "east"]])

fig, axes = plt.subplots(1, 2, figsize=(12, 5))
for ax, document, title in [(axes[0], first, "octagons and squares, no window"), (axes[1], second, "explicit lattice")]:
    cartogram = SymbolCartogram.from_tilegram(document)
    ids = [document["regions"][i]["id"] for i in cartogram.symbols["original_index"]]
    colors = dict(zip([r["id"] for r in document["regions"]], ["#4c72b0", "#dd8452", "#55a868"]))
    cartogram.plot(ax=ax, facecolor=[colors[x] for x in ids], label=ids, edgecolor="white", linewidth=1.5)
    ax.set_title(title)
    m = cartogram.layout_result.metrics.algorithm
    lines.append(f"{title}: regions_correct {m.regions_correct}, split {m.n_split_groups}, holes {m.n_holes}")
fig.tight_layout()
fig.savefig(HERE / "fig_external.png", dpi=100)
(HERE / "checks.txt").write_text("\n".join(lines) + "\n")
