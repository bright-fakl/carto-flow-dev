---
title: "PR 370: tile layout on the sphere, one tile per region"
description: "The tile layout gets a sphere mode with an icosahedral hexagon grid; the layout does not choose the sphere on projection auto."
kind: pr
pr: 370
url: https://github.com/bright-fakl/carto-flow/pull/370
topic: sphere tiles
project: carto-flow
branch: feat/sphere-tiles
base: refactor/tile-lattice
date: 2026-12-21
before: "planar tiles (Equal Earth or a local equal-area projection)"
after: "sphere tiles (icosahedral hexagon grid)"
inputs: "world countries, world without Antarctica, US states, Pacific rim, Europe, Arctic, South with Antarctica, five countries"
---

# PR 370: tile layout on the sphere

Stacked on 369. One tile per region on an icosahedral hexagon grid. Planar output is unchanged.

## Planar results are bit-identical

All 33 planar cases of the 369 report (hex and square, spacing, islands, groups, tile counts, points, holes, pre_morph) give the same output hash before and after: 33 of 33 identical.

## Tile counts and area spread

Relative tile area (tile area divided by the mean) after Lloyd relaxation, and the grid chosen for each input. The planar column is the tile count of the planar layout for the same `tile_scale`.

| input | regions | grid (m,n) | sphere tiles | planar tiles | area min | area max |
|---|---|---|---|---|---|---|
| world | 177 | (6,3) | 632 | 565 | 0.83 | 1.03 |
| world without Antarctica | 176 | (7,2) | 672 | 604 | 0.82 | 1.03 |
| US states | 51 | (12,7) | 2772 | 365 | 0.77 | 1.03 |
| Pacific rim | 37 | (6,0) | 362 | 286 | 0.85 | 1.03 |
| Europe | 51 | (9,1) | 912 | 337 | 0.81 | 1.03 |
| Arctic | 18 | (3,3) | 272 | 77 | 0.86 | 1.03 |
| South with Antarctica | 1 | (3,2) | 192 | 83 | 0.88 | 1.02 |
| five countries | 5 | (11,0) | 1212 | 163 | 0.80 | 1.03 |

The sphere grid covers the whole earth, so a set of regions that covers a small part of it needs many tiles (US states 2772). The layout raises above 6000 tiles. The area spread grows with the grid (4002 tiles: 0.75 to 1.04).

## Quality against planar

Same inputs and `tile_scale`; the planar layout is the default projection of the planar run. "Kept" counts neighbor pairs of regions whose tiles are neighbors; "true contacts" is the share of tile contacts that are contacts of the regions; displacement is the mean distance of a tile from its region.

| input | kept sphere | kept planar | true contacts sphere | planar | displacement sphere | planar |
|---|---|---|---|---|---|---|
| world | 224/310 | 227/310 | 0.60 | 0.61 | 1023 km | 1073 km |
| world without Antarctica | 230/310 | 228/310 | 0.63 | 0.62 | 956 km | 1009 km |
| US states | 94/109 | 95/109 | 0.82 | 0.84 | 323 km | 353 km |
| Pacific rim | 35/37 | 35/37 | 0.63 | 0.57 | 1126 km | 1234 km |
| Europe | 58/78 | 58/78 | 0.69 | 0.72 | 940 km | 1007 km |
| Arctic | 13/18 | 12/18 | 0.65 | 0.55 | 1636 km | 1374 km |
| five countries | 4/4 | 4/4 | 0.67 | 0.80 | 432 km | 426 km |

The sphere result keeps as many neighbors as the planar one, with smaller displacement for most inputs. It does not do better on neighbors because the same solver and weights are used. World shifted in longitude by 100 and 180 degrees, so that Africa and Europe lie across longitude 180: 225 and 224 of 310 kept (230 unshifted), all tiles valid.

## Run times

World countries, one tile per region, steady state about 4 to 5 seconds. The sphere pipeline starts with the existing `sphere_data` step (2.3 s of that for world, the pyproj transforms), the grid costs 0.5 s the first time and is cached, the problem setup 0.2 s and the solver 1.2 s.

| input | first call | second call | grid | input preparation | solver |
|---|---|---|---|---|---|
| world | 4.7 s | 4.2 s | 0.49 s | 2.35 s | 1.17 s |
| US states | 3.7 s | 1.5 s | 2.18 s | 0.70 s | 0.38 s |
| Europe | 1.8 s | 1.1 s | 0.70 s | 0.55 s | 0.22 s |

Grid construction alone: 632 tiles 0.5 s, 2772 tiles 2.4 s, 5762 tiles 5.2 s.

## Figures

Left: planar tiles with the input outline (red); right: sphere tiles with the input outline from several directions.

![world](fig_world.png)
![world without Antarctica](fig_world_no_antarctica.png)
![Pacific rim](fig_pacific.png)
![US states](fig_us_states.png)
![Europe](fig_europe.png)
![Arctic](fig_arctic.png)
![South with Antarctica](fig_south.png)
![five countries](fig_five_countries.png)

## Not covered, open points

- Landmarks work (tested). `tile_count` above 1, `group_by`, `compactness`, `pre_morph`, point input raise.
- A grid of more than 6000 tiles raises; small region sets need the plane or a larger `tile_scale`.
- 368 was not needed: tiles are centered on the poles.
