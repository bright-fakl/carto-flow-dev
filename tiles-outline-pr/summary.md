---
title: Tile layouts stay inside the outline of the map
description: Tiles are only placed where the projection covers the earth. Compare before and after for the world in three projections; the cylindrical rows show the largest cost, and the US layout is identical.
kind: pr
pr: 285
url: https://github.com/bright-fakl/carto-flow/pull/285
related: tiles-outline-prototype, projection-outline-error-pr
issue: 280
topic: symbol
project: carto-flow
branch: feat/tiles-inside-outline
base: fix/projection-outline-error
date: 2026-12-14 01:00
before: fix/projection-outline-error (limit switched off)
after: feat/tiles-inside-outline
inputs: world countries (bundled) in Equal Earth, Mollweide and cylindrical equal-area, 1 and about 600 tiles; US states in EPSG:5070
---

## Change

With data in a projected coordinate system, lattice tiles with a corner that the projection does not cover are removed
before tiles are assigned. A layout whose lattice lies within the covered area is unchanged. This applies to input
given in a world projection too.

## Judgement

- No tile is off the map after the change (7 to 70 tiles before). Every region keeps its tile count.
- The US states layout is identical.
- Equal Earth and Mollweide: the mean distance of a tile to its region changes by at most 0.05 tile widths. The
  largest distance changes between -0.9 and +0.9.
- Cylindrical equal-area is worse: the mean distance rises from 0.75 to 1.16 and from 1.48 to 2.00 tile widths, the
  largest from 4.2 to 6.3 and from 6.7 to 9.8. This map is low and crowded at the top, where 22 and 70 tiles stood off
  the map before.
- Symbols drawn larger than their tile can still reach beyond the outline.
- The flow density layout is not changed and was not tried.

figure: tiles.png — Input, before (tiles off the map in red) and after.

## Runs

Distances are from the region (0 inside it) to the center of its tile, in tile widths.

| input | state | tiles off the map | regions with their count | split groups | mean distance | largest distance | seconds | after against before |
|---|---|---|---|---|---|---|---|---|
| Equal Earth: one hexagon per country | before | 11 | 177/177 | 0 | 0.81 | 4.0 | 3.9 | - |
| Equal Earth: one hexagon per country | after | 0 | 177/177 | 0 | 0.81 | 3.8 | 3.0 | differs |
| Equal Earth: about 600 tiles | before | 19 | 177/177 | 3 | 1.56 | 6.8 | 7.5 | - |
| Equal Earth: about 600 tiles | after | 0 | 177/177 | 2 | 1.56 | 7.5 | 4.3 | differs |
| Mollweide: one hexagon per country | before | 7 | 177/177 | 0 | 0.79 | 4.0 | 3.3 | - |
| Mollweide: one hexagon per country | after | 0 | 177/177 | 0 | 0.81 | 3.1 | 3.2 | differs |
| Mollweide: about 600 tiles | before | 31 | 177/177 | 2 | 1.57 | 7.3 | 8.0 | - |
| Mollweide: about 600 tiles | after | 0 | 177/177 | 2 | 1.62 | 8.2 | 2.9 | differs |
| cylindrical equal-area: one hexagon per country | before | 22 | 177/177 | 0 | 0.75 | 4.2 | 3.1 | - |
| cylindrical equal-area: one hexagon per country | after | 0 | 177/177 | 0 | 1.16 | 6.3 | 3.3 | differs |
| cylindrical equal-area: about 600 tiles | before | 70 | 177/177 | 2 | 1.48 | 6.7 | 7.7 | - |
| cylindrical equal-area: about 600 tiles | after | 0 | 177/177 | 1 | 2.00 | 9.8 | 5.0 | differs |
| US states (unchanged expected) | before | 0 | 49/49 | 0 | 0.33 | 2.0 | 1.2 | - |
| US states (unchanged expected) | after | 0 | 49/49 | 0 | 0.33 | 2.0 | 1.2 | identical |

`make_figures.py` writes the figure and the table.
