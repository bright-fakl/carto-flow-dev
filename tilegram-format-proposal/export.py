"""Prototype of the tilegram document: export TileLayout results, then check and draw them from the JSON alone.

Run from a carto-flow checkout of feat/tiles-size::

    PYTHONPATH=<carto-flow-dev>/tile-quality:<carto-flow-dev>/tile-design-study:\
<carto-flow-dev>/tile-rules-prototype:<carto-flow-dev>/tile-references uv run python export.py

Writes <case>.tilegram.json, checks.txt and fig_from_document.png next to this script. Not carto-flow code.
"""
import json
import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shapely
from matplotlib.patches import Polygon as Patch

import harness as H
from carto_flow.geo_utils.adjacency import find_bordering_pairs
from carto_flow.symbol_cartogram import TileLayout, create_symbol_cartogram

HERE = Path(__file__).resolve().parent
warnings.simplefilter("ignore")


def rounded(a):
    return np.round(np.asarray(a, dtype=float), 6).tolist()


def export(data, tiling="hexagon", tile_count=None, group_by=None):
    gdf = data["gdf"]
    kw = {k: v for k, v in (("tile_count", tile_count), ("group_by", group_by)) if v}
    cartogram = create_symbol_cartogram(gdf, layout=TileLayout(tiling=tiling), show_progress=False, **kw)
    lr = cartogram.layout_result
    tr = lr.tiling_result
    ts = tr.tile_set
    cell, aspect = np.asarray(ts.cell), np.asarray(ts.aspect)
    u, v = np.asarray(ts.tiling.translation_u), np.asarray(ts.tiling.translation_v)
    adj, corner = tr.adjacency.tocsr(), tr.vertex_adjacency.tocsr()

    def offsets(matrix, a):
        found = set()
        for k in np.flatnonzero(aspect == a):
            for n in matrix.indices[matrix.indptr[k] : matrix.indptr[k + 1]]:
                found.add((int(cell[n, 0] - cell[k, 0]), int(cell[n, 1] - cell[k, 1]), int(aspect[n])))
        return sorted(map(list, found))

    prototiles = []
    for a in range(int(aspect.max()) + 1):
        k = int(np.flatnonzero(aspect == a)[0])
        shift = cell[k, 0] * u + cell[k, 1] * v
        prototiles.append(dict(
            polygon=rounded(np.asarray(tr.polygons[k].exterior.coords)[:-1] - shift),
            center=rounded(np.asarray(tr.centers)[k] - shift),
            neighbors=offsets(adj, a),
            corner_neighbors=offsets(corner, a),
        ))

    ref = lambda t: [int(cell[t, 0]), int(cell[t, 1]), int(aspect[t])]
    centers = np.asarray(tr.centers)
    position = np.array([t.position for t in lr.transforms])
    tile = np.argmin(((position[:, None] - centers[None]) ** 2).sum(-1), axis=1)
    source = np.arange(len(tile)) if lr.source_indices is None else np.asarray(lr.source_indices)

    geoms = list(shapely.make_valid(np.asarray(list(gdf.geometry), dtype=object)))
    name = next((c for c in ("State Abbreviation", "name", "County Name") if c in gdf.columns), None)
    counts = np.bincount(source, minlength=len(gdf))
    regions = []
    for i, label in enumerate(gdf.index):
        region = dict(id=str(label), name=str(gdf[name].iloc[i]) if name else str(label), tiles=int(counts[i]))
        if group_by:
            region["group"] = str(gdf[group_by].iloc[i])
        regions.append(region)
    outline = np.array([np.sqrt(g.area) for g in geoms])
    relations = [
        dict(a=str(gdf.index[a]), b=str(gdf.index[b]), weight=round(float(min(w / min(geoms[a].length, geoms[b].length), 1.0)), 4))
        for a, b, w in find_bordering_pairs(geoms)
    ]
    step = float(np.sqrt(tr.polygons[0].area))

    def shapes(g):
        g = g.simplify(0.03 * step)
        return [[rounded(p.exterior.coords)] + [rounded(r.coords) for r in p.interiors]
                for p in shapely.get_parts(g) if p.geom_type == "Polygon" and not p.is_empty]

    document = dict(
        format="tilegram",
        version="1.0",
        producer=dict(name="carto-flow", version="prototype"),
        lattice=dict(type="periodic", basis=[rounded(u), rounded(v)], prototiles=prototiles),
        constraints=dict(tile_counts="fixed"),
        regions=regions,
        groups=[dict(id=str(g), name=str(g)) for g in sorted(set(gdf[group_by]))] if group_by else [],
        relations=relations,
        references=[dict(id="original", name="Original map",
                         shapes=[dict(region=str(label), polygons=shapes(g)) for label, g in zip(gdf.index, geoms)])],
        assignment=[[ref(t), str(gdf.index[s])] for t, s in zip(tile, source)],
        edits=[],
    )
    return document, lr


def polygon(document, ref):
    lattice = document["lattice"]
    i, j, k = ref
    u, v = np.asarray(lattice["basis"])
    return np.asarray(lattice["prototiles"][k]["polygon"]) + i * u + j * v


def check(name, document, lr, say):
    """Tiles rebuilt from the document against the polygons and adjacency of the result."""
    tr = lr.tiling_result
    ts = tr.tile_set
    refs = [[int(c[0]), int(c[1]), int(a)] for c, a in zip(np.asarray(ts.cell), np.asarray(ts.aspect))]
    error = max(np.abs(polygon(document, r) - np.asarray(p.exterior.coords)[:-1]).max() for r, p in zip(refs, tr.polygons))
    index = {tuple(r): t for t, r in enumerate(refs)}
    adj = tr.adjacency.tocsr()
    bad = 0
    for t, (i, j, k) in enumerate(refs):
        want = {index.get((i + di, j + dj, b)) for di, dj, b in document["lattice"]["prototiles"][k]["neighbors"]} - {None}
        bad += want != set(map(int, adj.indices[adj.indptr[t] : adj.indptr[t + 1]]))
    tile_span = np.sqrt(tr.polygons[0].area)
    full = len(json.dumps(document, separators=(",", ":")))
    bare = len(json.dumps({**document, "references": []}, separators=(",", ":")))
    say(f"{name:22s} regions {len(document['regions']):4d} placed tiles {len(document['assignment']):4d} "
        f"prototiles {len(document['lattice']['prototiles'])} polygon error {error / tile_span:.1e} of a tile "
        f"neighbor mismatches {bad} of {len(refs)} | {full / 1000:.0f} kB, {bare / 1000:.0f} kB without outlines")


def draw(ax, document, title):
    ids = [r["id"] for r in document["regions"]]
    names = {r["id"]: r["name"] for r in document["regions"]}
    groups = {r["id"]: r.get("group") for r in document["regions"]}
    keys = sorted({groups[i] or i for i in ids})
    cmap = plt.get_cmap("tab20")
    for ref, region in document["assignment"]:
        p = polygon(document, ref)
        color = np.array(cmap(keys.index(groups[region] or region) % 20)[:3]) * 0.5 + 0.5
        ax.add_patch(Patch(p, fc=color, ec="#444444", lw=0.5))
        ax.text(*p.mean(0), names[region][:4], ha="center", va="center", fontsize=5.5)
    for shape in document["references"][0]["shapes"]:
        for rings in shape["polygons"]:
            ax.add_patch(Patch(np.asarray(rings[0]), fc="none", ec="#000000", lw=0.35, alpha=0.35))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(title, fontsize=11)


states = H.load("states")
seats = H.load("seats")
regions = H.load("regions")
cases = [
    ("states-hexagon", states, dict()),
    ("states-triangle", states, dict(tiling="triangle")),
    ("states-by-region", regions, dict(group_by=regions["col"])),
    ("house-seats", seats, dict(tile_count=seats["col"])),
]
out = open(HERE / "checks.txt", "w")


def say(text):
    print(text, flush=True)
    out.write(text + "\n")


fig, axes = plt.subplots(2, 2, figsize=(16, 11))
for ax, (name, data, kw) in zip(axes.flat, cases):
    document, lr = export(data, **kw)
    (HERE / f"{name}.tilegram.json").write_text(json.dumps(document, separators=(",", ":")))
    document = json.loads((HERE / f"{name}.tilegram.json").read_text())
    check(name, document, lr, say)
    draw(ax, document, f"{name}: drawn from the document alone")
fig.tight_layout()
fig.savefig(HERE / "fig_from_document.png", dpi=100)
