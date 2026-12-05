---
title: "Tiles layout: tile size option and hole counts"
description: On top of 216. TileLayout takes a tile_size, and its metrics count enclosed unused tiles; layouts at 0.8 to 1.25 times the default size.
kind: pr
pr: 217
url: https://github.com/bright-fakl/carto-flow/pull/217
topic: symbol
project: carto-flow
branch: feat/tiles-size
base: feat/tiles-adjacency
related: tile-adjacency-pr, tile-single-assignment-pr, tile-parity
date: 2026-12-05 20:00
before: feat/tiles-adjacency (216, draft)
after: feat/tiles-size, 0f41608 (later merges of 216 do not change layouts without a supplied matrix)
inputs: US states, Europe, Africa, Washington and South Carolina counties (one tile per region), US states grouped by region, US House seats as tile_count; hexagon lattice.
---

## Change

- `TileLayout(tile_size=...)` sets the lattice tile size, in the units of `TileMetrics.tile_size`. None (default) keeps the previous size, the mean area of a needed tile. Giving the default size explicitly yields the same layout.
- A size that is not a positive finite number raises `ValueError`, as does one that gives a lattice of more than 200,000 tiles.
- `TileMetrics` gains `n_holes` (unused tiles with no path over unused tiles to the lattice edge) and `n_land_holes` (those more than half over the input). `n_pockets` is unchanged.

## Tile sizes around the default

Factor of the default size. Touching: bordering pairs of regions whose tiles touch; alone: regions touching none of their neighbors; split: land masses or groups in more pieces than their land areas. The hole counts of the new metrics agree with the independent count of the test harness in every row.

| input | factor | touching | false contacts | alone | split | holes (over land) | pockets |
|---|---|---|---|---|---|---|---|
| states | 0.8 | 89/107 | 20 | 0 | 0 | 0 (0) | 3 |
| states | 0.9 | 92/107 | 18 | 0 | 0 | 0 (0) | 3 |
| states | 1.0 | 91/107 | 18 | 0 | 0 | 0 (0) | 4 |
| states | 1.1 | 93/107 | 22 | 0 | 0 | 0 (0) | 0 |
| states | 1.25 | 91/107 | 25 | 0 | 0 | 0 (0) | 1 |
| europe | 0.8 | 54/71 | 15 | 0 | 0 | 0 (0) | 4 |
| europe | 0.9 | 55/71 | 16 | 0 | 0 | 0 (0) | 3 |
| europe | 1.0 | 55/71 | 16 | 0 | 0 | 0 (0) | 3 |
| europe | 1.1 | 55/71 | 16 | 0 | 0 | 0 (0) | 5 |
| europe | 1.25 | 56/71 | 18 | 0 | 0 | 0 (0) | 4 |
| africa | 0.8 | 85/109 | 19 | 0 | 0 | 0 (0) | 4 |
| africa | 0.9 | 86/109 | 22 | 0 | 0 | 0 (0) | 3 |
| africa | 1.0 | 84/109 | 32 | 0 | 0 | 0 (0) | 0 |
| africa | 1.1 | 85/109 | 32 | 0 | 0 | 0 (0) | 2 |
| africa | 1.25 | 84/109 | 34 | 0 | 0 | 0 (0) | 1 |
| co:Washington | 0.8 | 63/78 | 12 | 0 | 0 | 0 (0) | 4 |
| co:Washington | 0.9 | 65/78 | 16 | 0 | 0 | 0 (0) | 2 |
| co:Washington | 1.0 | 65/78 | 18 | 0 | 0 | 0 (0) | 1 |
| co:Washington | 1.1 | 65/78 | 22 | 0 | 0 | 0 (0) | 2 |
| co:Washington | 1.25 | 64/78 | 21 | 0 | 0 | 0 (0) | 1 |
| co:South Carolina | 0.8 | 93/107 | 14 | 0 | 0 | 0 (0) | 3 |
| co:South Carolina | 0.9 | 92/107 | 15 | 0 | 0 | 0 (0) | 3 |
| co:South Carolina | 1.0 | 91/107 | 18 | 0 | 0 | 0 (0) | 0 |
| co:South Carolina | 1.1 | 90/107 | 20 | 0 | 0 | 0 (0) | 0 |
| co:South Carolina | 1.25 | 91/107 | 22 | 0 | 0 | 0 (0) | 0 |
| regions | 0.8 | 74/107 | 43 | 0 | 0 | 0 (0) | 2 |
| regions | 0.9 | 78/107 | 39 | 0 | 0 | 0 (0) | 1 |
| regions | 1.0 | 80/107 | 38 | 0 | 0 | 0 (0) | 0 |
| regions | 1.1 | 80/107 | 40 | 0 | 0 | 0 (0) | 0 |
| regions | 1.25 | 83/107 | 37 | 0 | 0 | 0 (0) | 0 |
| seats | 0.8 | 73/107 | 24 | 1 | 0 | 0 (0) | 3 |
| seats | 0.9 | 83/107 | 23 | 1 | 0 | 0 (0) | 6 |
| seats | 1.0 | 87/107 | 23 | 1 | 0 | 1 (1) | 7 |
| seats | 1.1 | 86/107 | 25 | 0 | 0 | 0 (0) | 3 |
| seats | 1.25 | 94/107 | 25 | 0 | 0 | 0 (0) | 1 |

- All tile counts are exact and nothing is split at any of the sizes.
- The tiles do not stretch to the map: at smaller sizes the layout contracts into a smaller block inside the outline, and at larger sizes it reaches beyond it.
- Seats at 0.8 keep fewer touching pairs (73 against 87 of 107).
- Smaller tiles tend to give fewer false contacts and larger ones more; touching pairs change little except for the seats.

## Figures

![US states](fig_size_states.png)
![Europe](fig_size_europe.png)
![Africa](fig_size_africa.png)
![Washington counties](fig_size_co_Washington.png)
![South Carolina counties](fig_size_co_SouthCarolina.png)
![US states grouped by region](fig_size_regions.png)
![US House seats (tile_count)](fig_size_seats.png)

## Not done

Run time above about 2,000 regions was not worked on.

## Checks

`make check` clean, mypy clean on Python 3.10 and 3.13, test suite 2186 passed, 2 skipped, 4 xfailed. Docs build not run.

Script: `measure.py` (`measures.txt`).
