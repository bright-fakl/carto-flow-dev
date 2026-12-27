---
title: "PR 504: square tiles on the sphere"
description: "The tile layout gets square tiles on the sphere: a cube sphere with tile corners fitted for nearly equal areas. Hexagon results are unchanged."
kind: pr
pr: 504
url: https://github.com/bright-fakl/carto-flow/pull/504
topic: symbol
project: carto-flow
branch: feat/square-sphere-tiles
base: main
date: 2026-12-26
issue: 485
before: "square tiles only on a flat map"
after: "square tiles on the sphere (cube sphere)"
inputs: "world countries, US states, random points"
---

# PR 504: square tiles on the sphere

`TileLayout(tiling="square")` works with `projection="sphere"`, and with `"auto"` for whole-earth data. See the
[study](../square-sphere-tiles-study/).

## Figures

Input outlines are black. Hexagons are what main draws.

![](world.png)

![](us_states.png)

The two grids, colored by tile area: the whole globe, the north pole and a corner of the cube (for hexagons the same
three views).

![](grids.png)

Squares are the shape of their tile by default; plain squares are north-up.

![](symbols.png)

## Grid construction

| grid | tiles | build | peak memory added | tile area / mean |
|---|---|---|---|---|
| hexagon (6, 3) | 632 | 0.5 s | 1 MB | 0.83 to 1.03 |
| square, k = 11 | 726 | 0.06 s | 3 to 7 MB | 0.97 to 1.01 |
| hexagon (16, 0) | 2,562 | 3.1 s | 6 MB | 0.77 to 1.03 |
| square, k = 21 | 2,646 | 0.13 s | 6 to 10 MB | 0.96 to 1.01 |
| hexagon (14, 14) | 5,882 | 6.9 s | 10 MB | 0.72 to 1.05 |
| square, k = 31 | 5,766 | 0.23 s | 10 to 16 MB | 0.96 to 1.01 |

A grid is kept for the next call (under 0.03 ms). Square times and memory are the range of three runs.

The corners of the square grid are fitted with a sparse Jacobian, whose non-zero entries follow from which tile corners
each free angle moves. Against the fit with a dense Jacobian, for every k from 1 to 31: the corners differ by less than
0.0001 degree, the tile areas and the cost of the fit are the same, and so is the number of evaluations. At k = 31 the
allocations of the fit go from 60 MB to 5 MB (traced).

## Layouts

One run each with 2 numba threads. "First" includes building the grid. "Kept" is the share of neighboring regions whose
tiles share an edge; "or corner" also counts tiles that touch at a corner. Memory is the peak of the process.

| data | tiling | tiles | first | later | memory |
|---|---|---|---|---|---|
| world | hexagon | 632 | 5.3 s | 4.4 s | 422 MB |
| world | square | 726 | 4.6 s | 4.0 s | 424 MB |
| US states | hexagon | 3,242 | 6.2 s | 2.8 s | 417 MB |
| US states | square | 3,456 | 3.2 s | 2.6 s | 424 MB |

| case | tiling | kept | or corner | pockets | holes |
|---|---|---|---|---|---|
| world | hexagon | 77 % | 77 % | 21 | 3 |
| world | square | 57 % | 77 % | 16 | 2 |
| world, `pre_morph` | hexagon | 77 % | 77 % | 23 | 0 |
| world, `pre_morph` | square | 58 % | 78 % | 26 | 23 |
| world, no coast term | hexagon | 74 % | 74 % | 12 | 0 |
| world, no coast term | square | 57 % | 77 % | 13 | 1 |
| US states | hexagon | 89 % | 89 % | 2 | 0 |
| US states | square | 64 % | 87 % | 1 | 0 |
| US states, `pre_morph` | hexagon | 86 % | 86 % | 2 | 2 |
| US states, `pre_morph` | square | 63 % | 87 % | 1 | 0 |
| US states, `group_by` | hexagon | 71 % | 71 % | 0 | 0 |
| US states, `group_by` | square | 52 % | 79 % | 0 | 0 |

`tile_count` and `group_by` gave every region its number of tiles with no group split, on both grids. `components`,
point input, landmarks, rotation, saved files and tilegram documents also work on the square grid.

A hole is an unused tile that cannot be reached from the open area through edges. In the world run with `pre_morph`,
13 of the 23 holes of the square grid are closed through corners as well. On a flat Equal Earth map the same data has
8 holes with hexagons and 10 with squares.

## Hexagons

Identical to main for 8 inputs (world, with `pre_morph`, US states, with `tile_count`, with `group_by`, with rotation
and spaced components, points as cells and as disks): symbols, tiles, saved file, tilegram document, and the loaded,
applied and restyled cartograms.
