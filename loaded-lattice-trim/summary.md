---
title: "Loaded tilegrams leave out tiles beyond the map outline"
description: The lattice of a cartogram loaded from a document ends at the outline of the map, like a computed one
kind: pr
pr: 493
url: https://github.com/bright-fakl/carto-flow/pull/493
topic: symbol
project: carto-flow
branch: fix/loaded-lattice-trim
base: main
date: 2026-12-26
related: tilegram-off-map-tiles
before: plot_tiling in longitude and latitude raises for a reloaded world map
after: it plots; the loaded lattice holds the tiles inside the outline only
inputs: twelve boxes of 30 by 20 degrees around the equator, projection="EPSG:8857"
---

## Cause

A tilegram holds a periodic lattice, and `from_tilegram` builds the cells around the assigned tiles. On a map of the
whole earth, part of these lie beyond the outline of the map, where there is no longitude and latitude. A computed layout
removes such tiles from its lattice; a loaded one did not.

## Fix

With a projected coordinate system, the loaded lattice holds only the tiles inside the outline, tested the same way as in
a computed layout. Adjacency and the rim are derived from those tiles. `to_tilegram` writes the lattice of the document
unchanged.

![Lattice of the computed cartogram and of the loaded one, before and after](lattice.png)

## Numbers

| Input | Computed tiles | Loaded before | Loaded after |
|---|---|---|---|
| World, Equal Earth, hexagons | 31 | 225 | 49 |
| World, Equal Earth, squares | 24 | 80 | 50 |
| World, Mollweide, triangles | 46 | 364 | 110 |
| World, Robinson, squares | 24 | 80 | 56 |
| North polar map | 31 | 63 | 31 |
| World, two bands of latitude | 35 | 169 | 35 |
| Half of the world | 20 | 72 | 26 |
| Planar, no outline | 39 | 63 | 63 |

Pockets, holes, holes over land, split and stray tiles and the regions with their tile count are the same for the
computed and the loaded cartogram in all these cases, before and after. An explicit lattice gives the same numbers.

The tile numbers differ where the outline does not bound the lattice: a document does not hold the window of the layout,
and the loaded lattice reaches two cells beyond the assigned tiles.
