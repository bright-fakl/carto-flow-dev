"""Figures and checks for the tilegram document PR.

Run with the carto-flow checkout of the PR branch on the path:
    PYTHONPATH=<carto-flow>/src python make_figures.py
Writes fig_edit.png, checks.txt and states.tilegram.json next to this script.
"""
import json
import warnings
from pathlib import Path

import jsonschema
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon as Patch

from carto_flow.data import load_us_states
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram, tilegram_schema

warnings.simplefilter("ignore")
HERE = Path(__file__).resolve().parent

gdf = load_us_states()
gdf = gdf[~gdf["postal"].isin(["AK", "HI"])].set_index("postal")
gdf["size"] = 1.0
cartogram = create_symbol_cartogram(gdf, layout=TileLayout(tiling="hexagon"), show_progress=False)
document = cartogram.to_tilegram(name="name")
jsonschema.Draft202012Validator(tilegram_schema()).validate(document)
(HERE / "states.tilegram.json").write_text(json.dumps(document))


def tile_polygons(document):
    """Polygons of the window tiles, rebuilt from the lattice of the document alone."""
    lat = document["lattice"]
    u, v = np.asarray(lat["basis"][0]), np.asarray(lat["basis"][1])
    return {
        tuple(ref): np.asarray(lat["prototiles"][ref[2]]["polygon"]) + ref[0] * u + ref[1] * v
        for ref in map(tuple, lat["window"])
    }


def draw(ax, document, title, pairs=True):
    polys = tile_polygons(document)
    for ref, poly in polys.items():
        ax.add_patch(Patch(poly, closed=True, fc="#f4f4f4", ec="#dddddd", lw=0.4))
    owner = {tuple(t): r for t, r in document["assignment"]}
    for ref, region in owner.items():
        ax.add_patch(Patch(polys[ref], closed=True, fc="#9ecae1", ec="#3b6a8a", lw=0.8))
        c = polys[ref].mean(axis=0)
        ax.text(*c, region, ha="center", va="center", fontsize=6)
    for shape in document["references"][0]["shapes"]:
        for polygon in shape["polygons"]:
            ax.add_patch(Patch(np.asarray(polygon[0]), closed=True, fill=False, ec="#c0504d", lw=0.5, alpha=0.7))
    pts = np.vstack(list(polys.values()))
    ax.set_xlim(*pts[:, 0].clip(*np.percentile(pts[:, 0], [0, 100])).take([0, -1]) if False else (pts[:, 0].min(), pts[:, 0].max()))
    ax.set_ylim(pts[:, 1].min(), pts[:, 1].max())
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=10)


def metrics(c):
    m = c.layout_result.metrics.algorithm
    return f"split {m.n_split_groups}, stray {m.n_stray_tiles}, pockets {m.n_pockets}, holes {m.n_holes}"


# Hand edit: swap the tiles of two neighbors, and move a coastal tile of one region to a free tile far away.
edited_doc = json.loads(json.dumps(document))
entries = edited_doc["assignment"]
at = {r: i for i, (t, r) in enumerate(entries)}
entries[at["TX"]][1], entries[at["OK"]][1] = entries[at["OK"]][1], entries[at["TX"]][1]
taken = {tuple(t) for t, _ in entries}
polys = tile_polygons(edited_doc)
east = max((ref for ref in polys if ref not in taken), key=lambda ref: polys[ref].mean(axis=0)[0])
entries[at["ME"]][0] = list(east)
edited = cartogram.apply_tilegram(edited_doc)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
draw(axes[0], document, "Computed: tiles from the document alone, input outlines in red")
draw(axes[1], edited_doc, "Edited: TX and OK swapped, ME moved to the free tile in the east")
fig.tight_layout()
fig.savefig(HERE / "fig_edit.png", dpi=130, bbox_inches="tight")

# Checks
lines = []
lr = cartogram.layout_result
tiling = lr.tiling_result
rebuilt = tile_polygons(document)
cell, aspect = tiling.tile_set.cell, tiling.tile_set.aspect
dev = max(
    np.abs(np.asarray(tiling.polygons[t].exterior.coords)[:-1] - rebuilt[(int(cell[t, 0]), int(cell[t, 1]), int(aspect[t]))]).max()
    for t in range(len(cell))
)
lines.append(f"largest deviation of a tile rebuilt from the document: {dev:.2e} (tile size {tiling.tile_size:.3f})")
same = cartogram.apply_tilegram(document)
lines.append(f"unedited document applied: metrics equal = {same.layout_result.metrics == lr.metrics}, "
             f"tiles equal = {np.array_equal(same.layout_result.assignments, lr.assignments)}")
lines.append(f"document size: {len(json.dumps(document)) / 1000:.0f} kB, regions {len(document['regions'])}, "
             f"window tiles {len(document['lattice']['window'])}, relations {len(document['relations'])}")
lines.append(f"computed: {metrics(cartogram)}")
lines.append(f"edited:   {metrics(edited)}")
(HERE / "checks.txt").write_text("\n".join(lines) + "\n")
print("\n".join(lines))
