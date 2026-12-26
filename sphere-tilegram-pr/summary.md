---
title: Tilegrams of tile layouts on the sphere
description: The tilegram format gets a sphere lattice; to_tilegram, apply_tilegram and from_tilegram work on the sphere, and projection="auto" places tiles on the sphere for whole-earth data.
kind: pr
pr: 478
url: https://github.com/bright-fakl/carto-flow/pull/478
topic: symbol
project: carto-flow
branch: feat/sphere-tilegram
base: main
date: 2026-12-25
related: sphere-tilegram-design
before: origin/main @ 8c97444
after: feat/sphere-tilegram
inputs: world countries (bundled)
---

# Tilegrams of tile layouts on the sphere

The last planned step of issue 311, as designed in [the design page](../sphere-tilegram-design/).

- Third lattice type `"sphere"`: center and corners of every tile in longitude and latitude, and the pairs that share an
  edge. No flat layout in the document.
- `to_tilegram`, `apply_tilegram` and `from_tilegram` work on the sphere, also after `save()` and `load()`.
- `TileLayout` with `projection="auto"` computes whole-earth data on the sphere.

## projection="auto": default results change

Population of the world countries. Before, `"auto"` computed the tiles in Equal Earth; after, on the sphere. Both are
drawn with `plot_tiling`.

![auto before and after](fig_auto.png)

## Round trip and hand edit

No sizing column, so every symbol is its full tile. The black outlines are the tiles of Iceland, Madagascar and New
Zealand: before the edit on the left, after it on the right.

![globe over Africa](fig_roundtrip_africa.png)

![globe over the Pacific](fig_roundtrip_pacific.png)

| | tiles | regions with their tile count | split groups | pockets | holes | land holes |
|---|---|---|---|---|---|---|
| computed | 632 | 177 | 0 | 21 | 3 | 3 |
| loaded from its document | 632 | 177 | 0 | 21 | 3 | 3 |
| after the edit | 632 | 177 | 0 | 20 | 3 | 3 |

The document is about 0.29 MB, of which the lattice is 0.15 MB.

## group_by

![group_by computed and loaded](fig_groups.png)

## Differences from the design

- A sphere result saved before this change (not released) holds no grid: export, apply and `plot_tiling` ask to compute
  the layout again.
- The Equal Earth fallback emits two warnings: the one that announces the sphere, then the one that says Equal Earth is
  used.

## Limits

- The fallback is the flat layout as before. For very small regions spread over the earth it builds a very large window
  and can run out of memory, as `"auto"` did before.
- A document without reference outlines has no region positions, so `plot_displacement` raises.
- For point input, `apply_tilegram` reports `n_land_holes` without the disks or cells of the computed layout, as in the
  plane.
- Overlapping tiles and wrong neighbor pairs in a document from another producer are not detected.
- The largest grid (6,012 tiles) was not timed.
