---
title: "Tilegram document format"
description: Design of the JSON document that carto-flow writes and reads for hand-edited tile maps, and that a generic tilegram editor displays and changes; lattice, regions, assignment, edit list, carto-flow mapping and open decisions, with a prototype export checked on four layouts.
kind: proposal
topic: symbol
status: led-to
closed: 2026-12-10 00:39
project: carto-flow
issue: 218
related: tile-size-pr, tile-adjacency-pr, remove-grid-mosaic-proposal
date: 2026-12-05 21:45
inputs: carto-flow feat/tiles-size (bc3f5f9); US states on hexagon and triangle lattices, states grouped by region, US House seats as tile_count. The periodic structure was also checked on square and quadrilateral lattices, rotated and offset lattices and six isohedral types.
---

## Scope

A **tilegram document** is a self-contained JSON description of a tile map: a lattice of tiles, a set of regions, and which tiles each region holds. A producer writes it, an editor changes the assignment and returns it, the producer applies it.

- carto-flow is one producer. The editor (planned as `tilegram-editor`, a separate repository) must not need carto-flow or its concepts.
- Design and implementation of the editor wait for that repository. This page fixes the document and the carto-flow side ([#218](https://github.com/bright-fakl/carto-flow/issues/218)).

## Principles

1. **Geometry is data.** Tiles are polygons in the document. The editor computes no tilings.
2. **One source of truth.** `assignment` says where every region is. `edits` is a convenience record.
3. **Small core, optional rest.** Only `format`, `version`, `lattice`, `regions` and `assignment` are required.
4. **Nothing is lost.** An editor returns unknown fields and every `ext` entry unchanged.
5. **No geography assumed.** Coordinates are planar, y up. Regions can be anything.

## Top level

| field | required | content |
|---|---|---|
| `format` | yes | `"tilegram"` |
| `version` | yes | `"major.minor"`. Readers reject an unknown major version and accept unknown fields of a newer minor one. |
| `producer` | | `name`, `version` |
| `title`, `crs` | | free text; coordinate system of the plane, if it has one |
| `lattice` | yes | the tiles |
| `regions` | yes | what is placed |
| `groups` | | `id`, `name`, optional `color`, `properties` |
| `relations` | | pairs of regions that should touch |
| `references` | | background layers to compare with |
| `constraints` | | what the editor may change |
| `assignment` | yes | list of `[tile, region id]` |
| `edits` | | list of changes made |
| `ext` | | producer data, one key per namespace; also allowed on regions and groups |

## Lattice

Two types with one interface: a tile reference gives a polygon and its neighbors.

### Periodic

For regular and isohedral tilings. A tile reference is `[i, j, k]`: cell `(i, j)`, prototile `k`.

```json
{"type": "periodic",
 "basis": [[ux, uy], [vx, vy]],
 "prototiles": [
   {"polygon": [[x, y], ...],
    "center": [x, y],
    "neighbors": [[di, dj, k], ...],
    "corner_neighbors": [[di, dj, k], ...]}]}
```

- Tile `[i, j, k]` is the polygon of prototile `k` shifted by `i*u + j*v`. The prototile polygons are those of cell `(0, 0)`, so no separate origin is needed.
- `neighbors` share an edge, `corner_neighbors` (optional) only a corner; both are given as cell offsets.
- The lattice has no edge: the editor can place a tile anywhere, and the document stays small (one polygon per prototile).
- Rotated or mirrored tiles are separate prototiles. Curved edges are polygons with more points.

### Explicit

For anything without a period, or a fixed set of cells (a given geographic grid, an aperiodic tiling). A tile reference is its index in `tiles`.

```json
{"type": "explicit",
 "tiles": [{"polygon": [[x, y], ...], "center": [x, y], "id": "a1"}],
 "edges": [[0, 1], [0, 5], [1, 2]],
 "corner_edges": [[0, 6]]}
```

- `edges` lists each pair of tiles that share an edge once, as indexes into `tiles`; `corner_edges` (optional) lists pairs that only share a corner. This is the sparse form of an adjacency matrix: a tile has 3 to 12 neighbors, so a dense matrix would grow with the square of the tile count (9 million cells for 3,000 tiles) while the list grows linearly (about 9,000 pairs, 100 KB).
- `id` is optional and only for display; assignments refer to tiles by index.

## Regions, groups, relations, references

```json
"regions":   [{"id": "9", "key": 9, "name": "TX", "tiles": 38, "group": "South",
               "color": "#a0c4ff", "scale": 1.0, "properties": {"population": 29145505}}],
"relations": [{"a": "0", "b": "2", "weight": 0.14}],
"references": [{"id": "original", "name": "Original map",
                "shapes": [{"region": "9", "polygons": [[[[x, y], ...]]]}]}]
```

- `id`: unique string. `key`: any JSON value the producer wants back (for carto-flow, the index label).
- `tiles`: the number of tiles the region should have.
- `scale`: size of the symbol relative to its tile, for display.
- `relations.weight`: 0 to 1, how much the pair should touch; 1 if omitted. The editor can show pairs that do not touch and touching pairs that are not listed. carto-flow writes the supplied adjacency if there is one, else the shared border relative to the shorter outline.
- `references`: any number of layers in the same coordinates (original map, morphed map, an earlier layout drawn as outlines). A shape may name a region, a group or nothing. A layer holds either `shapes` or `href`, a relative path or URL of a separate GeoJSON file in the same coordinates with a region id in each feature's `id` or `properties.region`; this keeps large outlines out of the document.
- `constraints`: `{"tile_counts": "fixed"}` (default) or `"free"`. With `fixed`, a returned document gives every region exactly `tiles` tiles. An editor may hold regions unplaced while editing.

## Assignment and edits

```json
"assignment": [[[-5, 2, 1], "9"], [[-4, 1, 1], "30"]],
"edits": [
  {"op": "swap",
   "changes": [{"tile": [-5, 2, 1], "from": "30", "to": "9"},
               {"tile": [-4, 1, 1], "from": "9", "to": "30"}]},
  {"op": "move", "note": "keep the peninsula outside",
   "changes": [{"tile": [-4, 2, 0], "from": "12", "to": null},
               {"tile": [-3, 2, 0], "from": null, "to": "12"}]}]
```

- Every edit is a list of tile changes. `op` (`move`, `swap`, `add`, `remove`, or any other string) only labels it, so a new editor tool needs no format change.
- `from` and `to` make an edit reversible: undoing the list in reverse order from `assignment` gives the starting layout, which is therefore not stored.
- The list is the history after undo: undone steps are not in it.
- If edits and assignment disagree, the assignment counts and the reader warns.
- Edits are appended to those already in the document.

## Validity

A reader rejects: a tile reference outside the lattice; a tile assigned twice; an unknown region or group id; duplicate ids; with fixed counts, a region with the wrong number of tiles.

## carto-flow

### Mapping of features

| carto-flow | document |
|---|---|
| hexagon, square, triangle, quadrilateral, isohedral tilings; rotation and offset | periodic lattice |
| one tile per region | `tiles: 1` |
| `tile_count` | `tiles: n`; fixed counts |
| `group_by` | `groups`, `regions[].group` |
| supplied `adjacency` or geometric borders | `relations` |
| input geometries; pre-morphed geometries | `references` |
| value columns for coloring | `regions[].properties` |
| symbol `spacing` and sizes | `regions[].scale`, `ext` |
| tiling definition, tile size, layout type, rows skipped for null values | `ext["carto-flow"]` |
| tile metrics (split groups, holes) | not stored; recomputed on apply |

### Python calls (proposed)

```python
document = cartogram.to_tilegram(properties=["population"])   # dict, JSON-serializable
edited = cartogram.apply_tilegram(document)                    # new SymbolCartogram
```

- They belong to `SymbolCartogram`, not `LayoutResult`: only the cartogram has the index labels and input geometries.
- `apply_tilegram` returns a new cartogram with the same data and styling. It rebuilds `tiling_result` from the document's lattice over a window that contains all assigned tiles, then the tile and region tables and the metrics.
- It requires the same region ids as the cartogram's rows, the same lattice (within a tolerance) and, with `tile_count`, the same counts. Otherwise it raises `ValueError`.
- Only the assignment is applied. Replaying `edits` onto a newly computed layout is not part of #218.
- `SymbolCartogram.save()` keeps tile polygons and transforms but not the tile set, so it has to store the periodic lattice for a loaded cartogram to be exported.
- No new dependency: the document is plain dictionaries and lists.

## Prototype

`export.py` builds documents from current `TileLayout` results (it is not carto-flow code), then rebuilds the tiles from the JSON alone and compares them with the result.

| case | regions | placed tiles | prototiles | neighbor mismatches | size | without outlines |
|---|---|---|---|---|---|---|
| states, hexagon | 49 | 49 | 1 | 0 | 144 kB | 7 kB |
| states, triangle | 49 | 49 | 2 | 0 | 145 kB | 7 kB |
| states by region (`group_by`) | 49 | 49 | 1 | 0 | 145 kB | 8 kB |
| House seats (`tile_count`) | 49 | 433 | 1 | 0 | 205 kB | 13 kB |

Polygons agree to better than 1e-9 of a tile (`checks.txt`). Separately, the periodic description reproduced polygons and edge neighbors on hexagon, square, triangle and quadrilateral lattices, plain and rotated with an offset, and on isohedral types 1, 4, 28, 41, 76 and 93. Outlines, simplified to 3 % of a tile width, make up most of the size.

![the four layouts drawn from their documents](fig_from_document.png)

Examples: `states-hexagon.tilegram.json`, `states-triangle.tilegram.json`, `states-by-region.tilegram.json`, `house-seats.tilegram.json`. They contain no `ext`, `properties` or `edits`.

## GeoJSON export

A converter writes a GeoJSON FeatureCollection with one feature per region: the union of its tiles as a Polygon or MultiPolygon, `id` the region id, and `properties` holding `name`, `group`, `tiles` (count) and the region `properties`. It loses the lattice, relations, constraints and edits, so it is an output for maps and GIS tools, not an editing format. A reference layer with `href` uses the same shape in the other direction. From a carto-flow result the call is `cartogram.to_geojson()` (carto-flow#219, symbols in WGS 84); the document converter is a separate function of the tilegram tooling, for example `tilegram_to_geojson(document)`, so any producer's document can be converted. The converter unions tiles, while `cartogram.to_geojson()` writes the symbols.

## Not verified

- Applying a document back to a cartogram: nothing of the carto-flow side is implemented.
- Isohedral types other than the six above, and curved edges.
- Documents for thousands of regions.
- HexJSON import and export (it covers hexagon and square grids only). An editor could offer it; the core format does not depend on it.
- GeoJSON export is in 1.0, see below; it is not verified yet.

## Decisions

| question | recommendation |
|---|---|
| Name | decided 2026-12-07: format `"tilegram"`, repository `tilegram-editor` (not checked: whether the name is used elsewhere) |
| Both lattice types in 1.0? | decided 2026-12-07: yes: periodic is what carto-flow needs, explicit keeps the editor generic at little cost |
| Where the specification lives | decided 2026-12-07: with carto-flow's implementation for 3.0.0, with a JSON Schema; moved to `tilegram-editor` when that repository starts |
| Python names | decided 2026-12-07: `to_tilegram`, `apply_tilegram` on `SymbolCartogram` |
| Free tile counts in carto-flow | decided 2026-12-07: reject on apply: the counts come from the data |
| Apply to a different lattice (other tile size, recomputed layout) | decided 2026-12-07: reject in 3.0.0; replaying edits can be added later |
| Which layouts export | decided 2026-12-07 (follows from D1): `tiles` only; grid and mosaic are to be removed |
