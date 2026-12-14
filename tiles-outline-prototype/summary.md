---
title: Tiles limited to the outline of the map (prototype)
description: Tile layouts of the world place some tiles outside the Equal Earth map, which have no longitude and latitude. Removing those lattice tiles keeps every layout inside. Compare the middle and right columns.
issue: 280
kind: exploration
topic: symbol
project: carto-flow
related: projection-outline-error-pr
branch: fix/projection-outline-error
base: main
date: 2026-12-13 23:00
after: patch in make_figures.py, not library code
inputs: world countries of load_world() and subsets, hexagon and square tiles, tile counts by population, grouping by continent
status: led-to
closed: 2026-12-14 01:27
---

## Question

Can tile layouts of the world stay inside the outline of the map, so that they can be returned in longitude and
latitude?

## Method

Lattice tiles that are not fully inside the outline are removed before the assignment. The rest of the tile layout is
unchanged.

## Result

- Every case tried has no tile outside and returns longitude and latitude (7 of 7; 0 of 7 before).
- Every region keeps its tile count.
- The mean distance of a tile from its region changes by at most 0.09 tile widths (up or down). The largest distance
  grows in one case, without Antarctica, from 3.5 to 4.2 tile widths.
- Run time is the same or lower.

figure: world.png — Input, the layout as it is (tiles outside in red) and the layout limited to the outline.

## Runs

Distances are from the representative point of a region to the centers of its tiles, in tile widths.

| input | lattice | tiles outside | returns lon/lat | regions with their count | split groups | mean distance | largest distance | seconds |
|---|---|---|---|---|---|---|---|---|
| one hexagon per country | as it is | 11 | no | 177/177 | 0 | 1.22 | 6.1 | 3.3 |
| one hexagon per country | limited to the outline | 0 | yes | 177/177 | 0 | 1.22 | 6.1 | 2.7 |
| one square per country | as it is | 7 | no | 177/177 | 0 | 1.22 | 6.3 | 2.4 |
| one square per country | limited to the outline | 0 | yes | 177/177 | 0 | 1.24 | 6.3 | 2.3 |
| about 200 tiles by population | as it is | 2 | no | 177/177 | 0 | 2.02 | 8.3 | 1.3 |
| about 200 tiles by population | limited to the outline | 0 | yes | 177/177 | 0 | 2.05 | 8.3 | 1.2 |
| about 600 tiles by population | as it is | 19 | no | 177/177 | 3 | 3.76 | 16.9 | 6.9 |
| about 600 tiles by population | limited to the outline | 0 | yes | 177/177 | 2 | 3.79 | 16.9 | 3.8 |
| grouped by continent | as it is | 4 | no | 177/177 | 0 | 2.33 | 8.1 | 0.6 |
| grouped by continent | limited to the outline | 0 | yes | 177/177 | 0 | 2.24 | 8.1 | 0.6 |
| without Antarctica | as it is | 8 | no | 176/176 | 0 | 1.19 | 3.5 | 2.7 |
| without Antarctica | limited to the outline | 0 | yes | 176/176 | 0 | 1.20 | 4.2 | 2.6 |
| Asia, Oceania and North America | as it is | 2 | no | 72/72 | 0 | 0.92 | 2.2 | 1.1 |
| Asia, Oceania and North America | limited to the outline | 0 | yes | 72/72 | 0 | 0.93 | 2.2 | 1.1 |

## Before this goes into the library

- Only the outline of Equal Earth is handled here. The library needs the outline of whatever projection computes.
- Only the tiles are limited. Symbols drawn larger than their tile (`size_normalization="total"`, or `tile_scale`
  choices) can still cross the outline.
- A saved layout has to restore the limited lattice.
