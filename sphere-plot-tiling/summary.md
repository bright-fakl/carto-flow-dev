---
title: plot_tiling for the tile layout on the sphere
description: SymbolCartogram.plot_tiling draws the icosahedral grid, used and unused tiles, for a tile layout with projection="sphere"; it raised ValueError before.
kind: pr
pr: 396
url: https://github.com/bright-fakl/carto-flow/pull/396
topic: symbol
project: carto-flow
branch: feat/sphere-plot-tiling
base: main
date: 2026-12-22
before: origin/main (plot_tiling raised ValueError on the sphere)
after: feat/sphere-plot-tiling @ 0c48e1f
inputs: world countries (bundled)
---

# plot_tiling for the tile layout on the sphere

Part of issue 311. In each figure the input outlines are on the left and `plot_tiling` on the right.

- All tiles of the grid are drawn, used and unused. Symbols are drawn on top as `plot()` draws them.
- Coordinates: Equal Earth by default, or the `projection` argument. Tiles with no position in the projection (behind
  the horizon of an orthographic one) are left out.
- The grid indices follow from the tile count and the rotation from the position of one used tile. Nothing new is saved;
  a saved and loaded result draws the same.
- `to_tilegram` and automatic sphere selection are unchanged.

## One tile per country

![world](fig_world.png)

## Tiles only

![tiles only](fig_tiles_only.png)

## group_by

![group_by](fig_group_by.png)

## Globe view

`projection` set to an orthographic coordinate system centered on the view (30 degrees north, 20 degrees east). Tiles
that reach behind the horizon are left out, so the edge of the globe is ragged. The short line at the north pole is
the edge along longitude 180 that closes the outline of the pole tile. The unused tiles are drawn with darker edges than the default, as in the other figures,
so that they are visible.

![globe view](fig_globe.png)

## How-to corrections

Run with `projection="sphere"`: `tile_count`, `group_by`, `compactness`, `components`, `pre_morph` and point input work
(the how-to listed them as raising). `offset`, the square and triangle tilings and `pre_scale` raise `ValueError`.
`pre_morph` raises for point input, as on the plane. The point-input how-to said the tiles layout has no sphere mode.
