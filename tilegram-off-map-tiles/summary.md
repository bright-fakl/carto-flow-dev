---
title: "Tilegrams that assign tiles beyond the map outline"
description: apply_tilegram and from_tilegram reject such documents; why a reloaded tilegram draws other symbol sizes
kind: pr
pr: 492
url: https://github.com/bright-fakl/carto-flow/pull/492
topic: symbol
project: carto-flow
branch: fix/tilegram-off-map-tiles
base: main
date: 2026-12-26
related: trimmed-tile-references
before: a document with a tile beyond the outline of the map is accepted, and plots in longitude and latitude raise
after: it raises ValueError, naming the tiles and regions
inputs: twelve boxes of 30 by 20 degrees around the equator, projection="EPSG:8857"; a 3 by 3 grid of squares
---

## Rejected documents

A map of the whole earth has an outline, and beyond it there is no longitude and latitude. With a projected coordinate
system, a document that assigns a tile reaching beyond the outline is now rejected on load and on apply.

![A document with one region beyond the outline, before accepted and after rejected](rejected.png)

Documents that carto-flow writes are accepted: 46 layouts of world and polar data with tiles up to the outline, in 6
equal-area projections and three tilings, were exported, loaded and applied without a rejection.

## Symbol sizes of a reloaded tilegram

![Computed and reloaded symbols, without and with a sizing column](symbol-sizes.png)

The tilegram format does not hold symbol sizes, and `from_tilegram` draws each symbol as its full tile, as documented.
The computed layout draws a symbol smaller by two things that the document lacks:

| Cause | Reloaded / computed width |
|---|---|
| `spacing` of the layout (default 0.05) | 1.05 (1.2 for `spacing=0.2`) |
| Sizing column, in the example values 1 to 9 | 1.05 to 3.15 |

`apply_tilegram` keeps the sizes of the cartogram, with a ratio of 1. This is unchanged.

Options, none implemented:

1. Keep. `restyle(scale=1 / 1.05)` restores the default spacing where no sizing column is used.
2. Add an optional symbol size per region to the format (its width as a share of the tile). This restores spacing and
   sizing exactly, also in other readers.
3. Let `from_tilegram` apply the default spacing. It changes documents of other producers and does not restore a
   sizing column.

## Open

The lattice of a cartogram loaded from a document still has unused tiles beyond the outline, so its tile grid
(`plot_tiling`) cannot be plotted in longitude and latitude. The cartogram itself plots.
