---
title: "A loaded tilegram shows the tiles of the file"
description: A tilegram holds the tiles of the layout, and loading adds no empty tiles
kind: pr
pr: 493
url: https://github.com/bright-fakl/carto-flow/pull/493
topic: symbol
project: carto-flow
branch: fix/loaded-lattice-trim
base: main
date: 2026-12-26
related: tilegram-off-map-tiles
before: loading adds up to hundreds of empty tiles, and the tile grid of a reloaded world map cannot be plotted in longitude and latitude
after: loading gives the computed tiles; a file without them gives the assigned tiles only
inputs: twelve boxes of 30 by 20 degrees around the equator, projection="EPSG:8857"
---

## Problem

`from_tilegram` built all lattice cells around the assigned tiles, two cells beyond them. These tiles were not in the
file and not those of the computed layout. On a map of the whole earth part of them lay beyond the outline of the map,
so that `plot_tiling` in longitude and latitude raised.

## Design

- `to_tilegram` writes every tile of the layout, used or not, as the new optional field `lattice.canvas` of a periodic
  lattice: runs `[j, k, first i, last i]`, one per unbroken row of each prototile.
- A loaded periodic lattice has the tiles of the canvas and the assigned tiles. Without a canvas it has the assigned
  tiles only.
- A tile assigned outside the canvas joins it. The canvas does not limit which tiles may be assigned.
- `apply_tilegram` adds to the tiles only those that the document assigns.
- An explicit and a sphere lattice give all listed tiles. A tile grid plotted in another projection leaves out a tile
  that reaches beyond the outline of the map.
- A document that assigns a tile beyond the outline is still rejected.

![Tiles of the computed cartogram and of the loaded one](tiles.png)

## Tiles of a loaded cartogram

| Input | Computed | Loaded before | With canvas | Without canvas |
|---|---|---|---|---|
| World, Equal Earth, hexagons | 31 | 225 | 31 | 12 |
| World, Equal Earth, squares | 24 | 80 | 24 | 12 |
| World, Mollweide, triangles | 46 | 364 | 46 | 12 |
| World, Robinson, squares | 24 | 80 | 24 | 12 |
| North polar map | 31 | 63 | 31 | 8 |
| World, two bands of latitude | 35 | 169 | 35 | 12 |
| Half of the world | 20 | 72 | 20 | 5 |
| Planar, 9 regions | 39 | 63 | 39 | 9 |

## Pockets and holes without a canvas

They are found on the lattice pattern, without adding tiles to the cartogram: the places of the lattice up to two cells
beyond the assigned tiles, without the places beyond the outline of the map. A pocket is an empty place with more than
half of its neighbors assigned. A hole is an empty place with no way over empty places to the rim.

In 300 random assignments (planar hexagons, squares and triangles, a world map and a polar map) pockets, holes and holes
over land were the same as on the canvas of the computed layout.

## File size

| Map | Tiles | Assigned | Runs | Without (bytes) | With (bytes) | Added | Added, gzip |
|---|---|---|---|---|---|---|---|
| Grid of 3 by 3 | 39 | 9 | 9 | 2,403 | 2,553 | 150 | 52 |
| World, 12 boxes | 31 | 12 | 11 | 4,037 | 4,218 | 181 | 65 |
| US states | 159 | 49 | 19 | 125,231 | 125,536 | 305 | 117 |
| Grid of 40 by 40, hexagons | 4,837 | 1,600 | 101 | 346,872 | 348,694 | 1,822 | 822 |
| Grid of 40 by 40, squares | 4,624 | 1,600 | 68 | 346,765 | 348,016 | 1,251 | 192 |
| Grid of 40 by 40, triangles | 4,732 | 1,600 | 142 | 346,562 | 349,082 | 2,520 | 826 |

## Format

The field is optional and the version stays `1.0`, which no release has written yet. The schema and the format page
describe it.
