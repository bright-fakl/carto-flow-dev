"""Figures of the page: run with carto-flow of the PR branch on the path."""

import json
import warnings
from pathlib import Path

import matplotlib
from pyproj import Geod

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from carto_flow import create_symbol_cartogram, orthographic
from carto_flow.data import load_world
from carto_flow.symbol_cartogram import SymbolCartogram

warnings.filterwarnings("ignore")
OUT = Path(__file__).parent
world = load_world()


def save(fig, name):
    fig.savefig(OUT / name, dpi=110, bbox_inches="tight")
    plt.close(fig)


def tiles(**kwargs):
    return create_symbol_cartogram(world, "pop_est", layout="tiles", show_progress=False, **kwargs)


def draw(cartogram, ax, title, **kwargs):
    cartogram.plot_tiling(ax=ax, facecolor="continent", tile_edgecolor="#777777", legend=False, **kwargs)
    ax.set_title(title)
    ax.set_axis_off()


# projection="auto": before (the Equal Earth layout, as "auto" computed it) and after
before = tiles(projection="EPSG:8857")
after = tiles()
fig, axes = plt.subplots(1, 2, figsize=(16, 5))
draw(before, axes[0], 'before: "auto" computed in Equal Earth')
draw(after, axes[1], 'after: "auto" computes on the sphere')
save(fig, "fig_auto.png")

# export, read back, edit. Without a sizing column every symbol is its full tile, as in a loaded document.
after = create_symbol_cartogram(world, layout="tiles", show_progress=False)
document = json.loads(json.dumps(after.to_tilegram(name="name", properties=["continent"])))
loaded = SymbolCartogram.from_tilegram(document)
edited_document = json.loads(json.dumps(document))
used = {t for t, _ in document["assignment"]}
neighbors = {}
for a, b in document["lattice"]["edges"]:
    neighbors.setdefault(a, []).append(b)
    neighbors.setdefault(b, []).append(a)
tile_of = {label: t for t, label in document["assignment"]}
ids = {r.get("name"): r["id"] for r in document["regions"]}
# hand edits: move Iceland, Madagascar and New Zealand two tiles away into free tiles
moved = []
for name in ("Iceland", "Madagascar", "New Zealand"):
    start = tile_of[ids[name]]
    second = [u for t in neighbors[start] for u in neighbors[t] if u not in used and u not in neighbors[start]]
    target = second[0]
    for entry in edited_document["assignment"]:
        if entry[1] == ids[name] and entry[0] == start:
            entry[0] = target
    used.add(target)
    moved.append(name)
edited = after.apply_tilegram(edited_document)



def mark(ax, cartogram, view, center):
    """Outline the tiles of the three countries that face the viewer."""
    rows = [i for i, label in enumerate(world.index) if world.loc[label, "name"] in moved]
    frame = cartogram.layout_result.tiles_gdf
    frame = frame[frame.geometry_id.isin(rows)]
    middle = [Geod(ellps="WGS84").inv(*center, *g.representative_point().coords[0])[2] for g in frame.geometry]
    frame = frame[[distance < 8e6 for distance in middle]].to_crs(view)
    frame.boundary.plot(ax=ax, color="black", linewidth=2, zorder=10)


for name, center in (("fig_roundtrip_africa.png", (20, 10)), ("fig_roundtrip_pacific.png", (165, -20))):
    view = orthographic(center)
    fig, axes = plt.subplots(1, 3, figsize=(18, 6.2))
    draw(after, axes[0], "computed", projection=view)
    draw(loaded, axes[1], "from_tilegram of its document", projection=view)
    draw(edited, axes[2], "apply_tilegram: three tiles moved by hand", projection=view)
    mark(axes[0], after, view, center)
    mark(axes[2], edited, view, center)
    save(fig, name)

# groups
grouped = create_symbol_cartogram(world, layout="tiles", group_by="continent", show_progress=False)
document_g = json.loads(json.dumps(grouped.to_tilegram(properties=["continent"])))
fig, axes = plt.subplots(1, 2, figsize=(16, 5))
draw(grouped, axes[0], 'computed, group_by="continent"')
draw(SymbolCartogram.from_tilegram(document_g), axes[1], "from_tilegram of its document")
save(fig, "fig_groups.png")

for label, cartogram in (("computed", after), ("from document", loaded), ("edited", edited)):
    m = cartogram.layout_result.metrics.algorithm
    print(label, m.n_tiles, m.regions_correct, m.n_split_groups, m.n_pockets, m.n_holes, m.n_land_holes)
print("moved", moved, "bytes", len(json.dumps(document)), len(json.dumps(document["lattice"])))
