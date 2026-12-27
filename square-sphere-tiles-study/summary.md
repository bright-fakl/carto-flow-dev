---
title: Square tiles on the sphere (study)
description: Which grids give four-sided tiles on the whole globe, how much their tiles vary, how neighbors behave at the corners, what the sphere tile layout would need, and whether the tilegram format is affected.
kind: exploration
topic: symbol
project: carto-flow
date: 2026-12-26
status: led-to
related: square-sphere-tiles-pr
issue: 485
closed: 2026-12-26 23:27
---

Issue 485 (split from 311). Not planned for 3.0.0. A study only: no change to the library.

## Recommendation

- Use a **cube sphere**: the six faces of a cube, each cut into k by k tiles and blown up onto the globe. Move the
  tile corners so that all tiles have nearly the same area ("optimized" below). Tile areas are then 0.96 to 1.01 of
  the mean, better than today's hexagon grid.
- **Nothing has to change before 3.0.0.** A tilegram of square sphere tiles is already a valid version 1.0 file, and
  today's reader loads it.
- The work is small, about one pull request, because the existing solver runs on the grid without changes.

## The candidate grids

No grid can cover a globe with squares only. Somewhere there are corners where 3 tiles (or 5) meet instead of 4.
On a cube these are its 8 corners.

At about 600 tiles. "Area" is tile area divided by the mean. "Sides" is the longest side of a tile divided by the
shortest, worst tile. "Angles" are the smallest and largest corner angle (a square has 90).

| grid | area | sides | angles | remarks |
|---|---|---|---|---|
| cube, gnomonic (straight projection) | 0.45 to 1.84 | 1.40 | 64 to 120 | areas vary too much |
| cube, quadratic (used by the S2 library) | 0.76 to 1.22 | 1.39 | 65 to 120 | |
| cube, equiangular | 0.90 to 1.17 | 1.41 | 65 to 120 | one formula, simplest |
| **cube, optimized** | **0.98 to 1.01** | **1.39** | **76 to 120** | corners computed, under 2 s |
| cube, equal area (QSC) | 1.00 | 1.48 | 73 to 129 | curved edges, kinks along face diagonals |
| HEALPix | 1.00 | 1.67 | 54 to 146 | diamonds: every tile stands on a tip |
| rHEALPix | 1.00 | 1.76 | 53 to 180 | upright squares up to 42 degrees latitude; some polar tiles are triangles in effect |
| rhombic triacontahedron | 0.84 to 1.10 | 1.09 | 62 to 120 | rhombi, not squares; 3 and 5 tiles meet at corners |
| hexagons (today) | 0.82 to 1.03 | 1.63 | | 12 pentagons |

Tile area at several sizes (smallest to largest, relative to the mean):

| grid | 96 tiles | 600 | 2400 | 6144 |
|---|---|---|---|---|
| gnomonic | 0.62 to 1.54 | 0.45 to 1.84 | 0.41 to 1.89 | 0.39 to 1.90 |
| quadratic | 0.93 to 1.13 | 0.76 to 1.22 | 0.68 to 1.25 | 0.65 to 1.26 |
| equiangular | 0.94 to 1.12 | 0.90 to 1.17 | 0.87 to 1.18 | 0.85 to 1.18 |
| optimized | 0.99 to 1.00 | 0.98 to 1.01 | 0.96 to 1.01 | 0.96 to 1.01 |
| QSC, HEALPix, rHEALPix | 1.00 | 1.00 | 1.00 | 1.00 |

![](area_spread.png)

![](grids_globe.png)

Each grid: the whole globe, a corner where 3 tiles meet, and the north pole. Color is tile area.

![](grids_lonlat.png)

The same grids in longitude and latitude. HEALPix and rHEALPix have 588 and 600 tiles; the triacontahedron 480.

H3 and other hexagon or triangle systems are not four-sided. A latitude and longitude grid with fewer tiles per row
toward the poles has four-sided tiles, but the rows do not line up, so a tile touches 5 or 6 others like a brick.

## What differs from squares on a flat map

**Neighbors.** Every tile shares an edge with 4 tiles. An ordinary tile also touches 4 tiles at a corner only. The 24
tiles at the 8 cube corners touch only 3 that way, and the three tiles around a corner all share edges with each other.

![](neighbors.png)

Black: the tile. Blue: shares an edge. Orange: touches at a corner only.

**Rows and columns.** A row runs straight on across the cube edges and closes into a ring of 4k tiles. There are three
families of such rings, not two, and none is "the rows" or "the columns" of the globe. Going once around a cube corner
takes three right-angle turns instead of four.

**Rotation.** Tiles are not all upright. On the optimized grid about two thirds are within 10 degrees of north-up, the
median is 4 to 7 degrees, and around the poles every angle up to 45 degrees occurs.

**Poles and corners.** The poles are the middle of the top and bottom face. The corners are at latitude 35 north and
south, longitudes 45 and 135 east and west: near Iran, Japan and Australia, the others over sea. The `rotation` option
would move them east or west.

**Symbols drawn in tiles.** By default the symbol is the tile's own shape, so there is nothing to do. A plain square
(`restyle(symbol="square")`) is drawn north-up. In a turned tile it has to shrink to fit: on the US example its area is
0.63 of the tile-shaped symbol in the median, 0.42 at worst.

![](symbols.png)

Squares kept north-up (left) and turned with their tile (right). Drawn for this page, not by the library.

**Tile count.** A cube sphere has 6 k² tiles. The step from one size to the next is up to 56 % between 100 and 300
tiles, 31 % up to 1000 and 17 % above. Hexagons: 33, 16 and 5 %.

## Prototype with real data

The optimized grid was put in place of the hexagon grid inside the tile layout. The solver is unchanged. Neighbor pairs
"kept" are the neighboring regions whose tiles share an edge; "or corner" also counts tiles that touch at a corner.

| data | tiles | kept | kept or corner |
|---|---|---|---|
| world, squares on the globe | 726 | 57 % | 77 % |
| world, hexagons on the globe | 632 | 77 % | 77 % |
| world, squares on a flat map | | 57 % | 75 % |
| world, hexagons on a flat map | | 75 % | 75 % |
| US states, squares on the globe | 3456 | 64 % | 87 % |
| US states, hexagons on the globe | 3242 | 89 % | 89 % |
| US states, squares on a flat map | | 64 % | 90 % |
| US states, hexagons on a flat map | | 85 % | 85 % |

The lower share for squares comes from the square itself (4 edge neighbors instead of 6). It is the same on a flat map,
so it is no problem of the sphere grid. `tile_count` and `group_by` also ran on the square grid (every region got its
number of tiles, no group was split).

![](proto_world.png)

![](proto_us_states.png)

## What the hexagon implementation assumes

| part | assumption | change for squares |
|---|---|---|
| grid (`_sphere_grid.py`) | icosahedron, indices (m, n), a pentagon on each pole | new module, same output: centers, corners, edge neighbors |
| solver and annealing | only neighbors and centers; straight-line push is off on the sphere | none |
| allocation (`tile_count`, `group_by`) | neighbor matrix; "more than half the neighbors" adapts to 4 | none |
| coast term, holes | angle and counts follow the number of neighbors | none |
| layout (`_on_sphere.py`) | only `tiling="hexagon"`; grid size rule; result says hexagon | allow square, choose k, name the tiling |
| metrics | pockets and holes from neighbors | none |
| saved results, restyle, `apply_tilegram` | the grid is stored as (m, n, rotation) and rebuilt as hexagons | store the grid family too; files without it stay hexagon |
| symbol drawing | every tile has its own polygon | none; `from_tilegram` names a hexagon as the common symbol, to be corrected |
| tilegram export | writes no corner contacts ("no two tiles share only a corner") | write `corner_edges` |

Size estimate: about 300 lines of source, 250 of tests and 50 of documentation, in one pull request.

## Tilegram format

The sphere lattice of the format lists every tile with its center, its corners and the pairs of tiles that share an
edge (`edges`) or only a corner (`corner_edges`). It does not say that the grid is icosahedral or hexagonal. So squares
need no new field.

Checked: the square US result was exported, `corner_edges` added by hand, and the file was read by the unchanged
`from_tilegram`, which drew all 49 tiles. `apply_tilegram` on the computed result rejected it, as expected while the
result rebuilds a hexagon grid.

A field that names the grid (for an editor, say) is not hard to add later: a minor version may add optional fields and
readers ignore fields they do not know. Edges are great-circle arcs, which fits the recommended grid; HEALPix, rHEALPix
and QSC have curved edges and would need many points per tile.

## Decisions for the owner

1. **When.** After 3.0.0, with nothing to prepare before the release. Recommended.
2. **Which grid.** Optimized cube (areas within 4 %, recommended, about 60 more lines) or equiangular cube (one
   formula, areas 0.85 to 1.18).
3. **`projection="auto"` with square tiles.** Today `tiling="square"` on data covering the whole earth is computed on a
   flat Equal Earth map, with a warning. Once squares work on the sphere, `"auto"` would use the globe, so the same
   call gives a different map in a later 3.x release. Recommended: accept and note it in the changelog.
4. **Corner contacts.** Keep "neighbors share an edge", as on a flat map (recommended), or count corner contacts too
   (would change flat-map results as well; a separate piece of work).
5. **Square symbols.** Keep them north-up, as on a flat map (recommended), or turn them with their tile.

## Not verified

`pre_morph`, `components`, point input and landmarks on the square grid; the effect of the coast term; how an older
carto-flow version reads a saved result of a square grid. The layout numbers are one run each.

## Noticed on the way

Today's hexagon grid gets less even as it grows: smallest tile 0.77 of the mean at 2562 tiles and 0.71 at 6252. More
relaxation steps do not change this. It is not part of this issue.
