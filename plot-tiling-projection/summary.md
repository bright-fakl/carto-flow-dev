---
pr: 397
kind: pr
title: "Draw the tiles of plot_tiling in the coordinates of its projection argument"
description: plot_tiling(projection=...) of a tile layout moved only the symbols; the tiles now move with them.
url: https://github.com/bright-fakl/carto-flow/pull/397
topic: symbol
project: carto-flow
branch: fix/plot-tiling-projection
base: main
date: 2026-12-22
before: origin/main @ 5e900c2
after: fix/plot-tiling-projection @ 4d3f97d
inputs: US states (census, without Alaska, Hawaii and Puerto Rico) and world countries (Natural Earth); both bundled.
---

## What changes

For a tile layout in a plane, `plot_tiling(projection=...)` passed the argument only to the symbol layer. The tiles
stayed in the layout coordinates. They are now converted as `plot()` converts the symbols.

- Data without a coordinate system is drawn unchanged.
- Tiles without a position in the projection (behind the horizon of an orthographic one) are left out, and
  `ValueError` is raised when no tile has one.

## Before and after

Black lines are the input outlines in the coordinates of the `projection` argument. The axis limits of both figures are
widened to show every layer.

Before: with EPSG:3857 the tiles are apart from the symbols and the outlines. With `projection=None` the tiles are in
meters and the symbols and outlines in degrees, so these shrink to a dot.

![Before: tile layers in the layout coordinates](before.png)

After: tiles, symbols and outlines share one coordinate system.

![After: all layers in the requested projection](after.png)

## Not changed

`plot_adjacency` and `plot_displacement` have the same kind of mismatch in separate code: their lines, nodes and arrows
stay in the layout coordinates while `projection` moves the symbols.
