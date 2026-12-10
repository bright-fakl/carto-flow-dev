---
title: "Save and load keep the tile data of a tile layout"
description: SymbolCartogram.save and load keep the tile set, adjacency, counts, metrics and region table, so a loaded cartogram can be exported and applied; saved triangle and quadrilateral layouts load.
kind: pr
pr: 247
url: https://github.com/bright-fakl/carto-flow/pull/247
topic: symbol
project: carto-flow
branch: feat/tile-save-load
base: main
date: 2026-12-10 12:00
before: main at 6ad12c0
after: feat/tile-save-load (one commit)
related: tilegram-document-pr
inputs: US states without AK and HI on hexagon and triangle lattices; test grids for square, quadrilateral, curved isohedral, tile_count and group_by.
---

## Change

- `save()` writes `tile_data` for a tile layout: tile set (isotile tiling, cell and aspect of each tile), tile adjacency, tile counts, allowed tiles, metrics and region table. `load()` restores them.
- A loaded cartogram supports `to_tilegram` and `apply_tilegram`.
- Fix: a saved triangle, quadrilateral or isohedral layout raised on `load()`. This was so on `main` before the change. Triangle and quadrilateral files written earlier load too.
- Files of carto-flow 2 load without the tile data.

## Before

![before](fig_before.png)

## After

![after](fig_after.png)

## Checks

- File size for the US states: 609 to 680 kB (hexagon), 538 to 604 kB (triangle).
- Loaded metrics equal the computed ones.
- Symbol cartogram tests: 468 passed. ruff and mypy pass.

## Not covered

- The styling is not saved, as before: a loaded cartogram that is applied or restyled takes the default styling.
- Voronoi and noncontiguous save/load is issue #220.
