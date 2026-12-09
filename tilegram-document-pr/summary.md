---
title: "Tilegram document: to_tilegram and apply_tilegram"
description: Export of a TileLayout result as a versioned JSON document that an editor can change, and apply of the edited tiles with recomputed metrics; with the JSON Schema that is the contract with the editor.
kind: pr
pr: 238
url: https://github.com/bright-fakl/carto-flow/pull/238
topic: symbol
project: carto-flow
branch: feat/tilegram-document
base: main
date: 2026-12-09 18:00
before: main at baabe09
after: feat/tilegram-document (one commit)
related: tilegram-format-proposal
inputs: US states without AK and HI on a hexagon lattice, index label the postal code; test grids for all tilings, tile_count, group_by, null sizes.
---

## Change

- `SymbolCartogram.to_tilegram(properties, name, title)` writes a document (version 1.0): periodic lattice (basis, prototile polygons, edge and corner neighbors as cell offsets, `window` with the tiles of the layout window), regions by index label (as text) with `tiles`, `group`, `scale`, bordering pairs, input outlines simplified to 3 % of a tile width, fixed tile counts, and the assignment.
- `apply_tilegram(document)` checks format and major version, the lattice, the regions against the data, tiles in the window, no tile twice, every region with its count; all problems are listed in one `ValueError`. It returns a new cartogram with the same styling and recomputed metrics.
- `tilegram_schema()` returns the JSON Schema (draft 2020-12, `$id` `urn:tilegram:schema:1`, no carto-flow concepts); it moves to the editor repository unchanged.
- Refactor in `TileLayout._compute`: `_split_into_pieces` and `occupancy_metrics` are shared with apply; results unchanged.

## Verification

![computed and edited tiles drawn from the document](fig_edit.png)

- Tiles rebuilt from the document alone deviate from the layout by 2.8e-14 (tile size 2.57). The unedited document applied gives identical tiles and metrics (`checks.txt`). 33 new tests; the tiles and legacy-load tests also pass (224 in total). ruff and mypy clean; the schema file is in the built wheel.
- Round trip equality is tested for hexagon, square, triangle, quadrilateral, a rotated and offset lattice, `tile_count`, `group_by`, null sizes and string labels.

## Decisions (made with you)

- Regions are the input geometries with a `group` field; tiles outside the window are rejected; every violation is a `ValueError`; schema as a package file without a validation dependency; `version` "major.minor".

## Open points

- `window` is part of the core lattice, not `ext["carto-flow"]` as asked: an editor needs it to know where tiles may go.
- Metrics of apply: a group counts as split only if it has more connected pieces than land parts, so an unedited export reproduces the computed metrics. Alternative: any group in several pieces.
- `load()` drops the tile set, `counts`, `metrics`, `tiles_gdf` and `allowed_tile_indices`, so a loaded cartogram cannot be exported; storing the lattice alone would not fix it. A persistence issue would be needed.
- Outlines come from the input GeoDataFrame; with `pre_scale=True` they are not the scaled geometries. Group `name` is not written (the group column is not stored). Explicit lattices are in the schema but not read by carto-flow.
