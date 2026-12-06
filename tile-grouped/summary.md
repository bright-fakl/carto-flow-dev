---
title: "tile_count and group_by: tiles layout against grid and mosaic"
description: Six inputs with several tiles per region or grouped regions, comparing the tiles layout (210) with mosaic and, for tile_count, grid.
kind: exploration
topic: symbol
project: carto-flow
related: tile-layout-pr, tile-single-assignment-pr
date: 2026-12-04 22:00
inputs: US states with House seats as tile_count; Europe (150 tiles) and South America (70 tiles) by population; 432 districts grouped by state; 49 states grouped by census division; New England counties grouped by state.
status: led-to
closed: 2026-12-06 00:32
---
## Question

Does the tiles layout hold up against grid and mosaic when regions get several tiles or are grouped? Results of 215 on these cases are identical to 210.

## Results (hexagon lattice)

Displacement mean/max in tile steps. Split: groups or regions in more than one piece. Within: touching share of adjacent members of the same group.

| case | layout | split | displacement | touch | false | within |
|---|---|---|---|---|---|---|
| seats | grid | 37 | 3.90/9.7 | .72 | 122 | |
| seats | mosaic | 0 | 2.48/4.2 | .81 | 30 | |
| seats | tiles c=.25 | 0 | 1.53/3.5 | .80 | 25 | |
| seats | tiles default | 0 | 2.15/4.4 | .81 | 23 | |
| europe 150 | grid | 14 | 1.75/3.5 | .86 | 40 | |
| europe 150 | mosaic | 0 | 1.38/3.6 | .70 | 27 | |
| europe 150 | tiles default | 0 | 0.75/2.6 | .77 | 21 | |
| s. america 70 | grid | 3 | 1.92/3.2 | .96 | 2 | |
| s. america 70 | mosaic | 0 | 1.21/3.0 | .65 | 3 | |
| s. america 70 | tiles default | 0 | 0.56/1.5 | .96 | 0 | |
| districts by state | mosaic | 0 | 2.54/5.0 | .85 | 25 | .58 |
| districts by state | tiles default | 0 | 2.19/4.3 | .81 | 22 | .60 |
| states by division | mosaic | 0 | 0.61/1.1 | 1.00 | 1 | .69 |
| states by division | tiles default | 0 | 0.73/1.2 | 1.00 | 1 | .85 |
| new england counties | mosaic | 1, one county unplaced | 0.58/1.5 | 1.00 | 1 | .54 |
| new england counties | tiles default | 0 | 0.56/0.9 | 1.00 | 1 | .79 |

All tile counts are exact. Tiles at compactness 0.25 and default never split a region or group. At compactness 1 it split one region or group on seats, Europe and districts, and displacement on the US cases roughly doubled.

## Figures

![seats](fig_seats.png)
![europe](fig_europe-pop.png)
![south america](fig_samerica-pop.png)
![districts](fig_districts.png)
![divisions](fig_divisions.png)
![new england](fig_newengland.png)

## Reading

- Tiles at default compactness is better than mosaic in South America and New England, and keeps group members together better (divisions, New England).
- On the US cases (seats, districts) tiles has a thin waist across the Mountain West where mosaic is fuller, and one one-tile hole in seats (Arizona/Utah). Whether that is worse than mosaic is a judgment from the figures.
- Both attach Britain to the continent in the Europe case.
- Compactness 1 is not reliable.

Scripts: `cases.py`, `compare_grouped.py`, `figs.py`; values in `results_<case>.json`.

## Outcome (2026-12-06)

The comparison is part of the basis of the removal plan.
