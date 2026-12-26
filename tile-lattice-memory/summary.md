---
title: "Tile layout: memory of large lattices, plots without reference outlines"
description: Memory no longer grows with the square of the lattice size; too large lattices raise early
kind: pr
pr: 488
url: https://github.com/bright-fakl/carto-flow/pull/488
topic: symbol
project: carto-flow
branch: fix/tile-memory-and-displacement-outlines
base: main
date: 2026-12-25
before: tiny regions spread over the earth run out of memory
after: ValueError before the lattice is built, with the tile_scale that fits
inputs: 18 boxes of 0.3 degrees spread over the earth; unit squares on grids, projected
---

## Cause

- With one tile per region, the annealing held a table of all pairs of lattice tiles. Its size grows with the square of
  the lattice, for any input.
- The lattice covers the whole map. Tiny regions spread over the earth need about 400,000 tiles, at about 9 KB each.
- The limit of 200,000 tiles applied only to a `tile_scale` below 1.
- `plot_displacement`, `plot_adjacency(use_original_positions=True)` and `plot_comparison` did not handle a cartogram
  without outlines of the regions.

## Fix

- The annealing looks up the neighbor list of a tile.
- The limit applies to every `tile_scale`; the message names the value that fits. A lattice restricted to the
  surroundings of the regions would avoid the limit and is not part of this change.
- A warning reports matrices above 2 GB with one tile per region, as with `tile_count`.
- The three plots raise a `ValueError` that names the missing reference outlines. Regions without an outline are left
  out when only some have one.

No layout result changes: six maps (states, Europe, world, sphere) give the same tiles before and after. No figures for
that reason.

## Measures

Peak memory of the process, about 0.33 GB before the layout starts, address space capped at 6 GB.

| Lattice tiles, regions | Before | After |
|---|---|---|
| 12,000, 18 | 0.50 GB | 0.45 GB |
| 25,000, 18 | 0.98 GB | 0.57 GB |
| 46,000, 400 | 2.74 GB | 1.39 GB |
| 98,000, 18 | fails (4.6 GB table) | 1.19 GB |
| 18 spread boxes | `MemoryError` at 4.75 GB | `ValueError` at 0.29 GB |
| 18 spread boxes, `tile_scale=2.1` | - | 2.7 GB, 30 s |

| Plot, tilegram without reference outlines | Before | After |
|---|---|---|
| `plot_displacement`, sphere | unrelated `ValueError` | `ValueError` naming the outlines |
| `plot_displacement`, plane | empty plot | the same |
| `plot_adjacency(use_original_positions=True)` | `OverflowError`, `ValueError`, `AttributeError` | the same |
| `plot_comparison` | error on the sphere, empty panel in the plane | the same |
