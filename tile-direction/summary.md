---
title: "Tiles layout: scoring the direction between neighbors"
description: Graded direction penalty for touching neighbors in place of the 90-degree cut-off; variants, measures and before/after figures. The chosen scheme is part of carto-flow#215.
kind: exploration
topic: symbol
project: carto-flow
related: tile-single-assignment-pr, tile-quality
date: 2026-12-05 18:00
before: carto-flow#215; touching neighbors are free below 90 degrees from the centroid direction and lost above
after: graded direction, in carto-flow#215; free up to half the angle between tile directions (30 degrees on hexagons), then growing with the cosine, lost from 120 degrees
inputs: 11 single-tile maps used during design (8 with hand-drawn references), 22 further district and county maps; hexagon lattice.
status: led-to
closed: 2026-12-06 00:31
---
## Where direction stood

Over all neighbor pairs, 1.2% are more than 90 degrees off in the hand-drawn maps and 0.5% in 215; the mean angle between touching neighbors is 29 degrees in both. There was no systematic gap to the references.

## Variants

Design maps / unseen maps. Over 60: share of touching neighbor pairs more than 60 degrees off. Order: an added cost for reversed direction, touching or not.

| variant | touching pairs | mean angle | over 60 | within one tile of references | shared contacts |
|---|---|---|---|---|---|
| free below 90 (215) | .816 / .855 | 28.9 / 24.4 | .093 / .055 | .929 | .606 |
| free below 75 | .802 / .851 | 26.6 / 24.0 | .056 / .043 | .935 | .606 |
| graded 30 to 90 | .794 / .836 | 24.4 / 22.0 | .037 / .019 | .917 | .618 |
| graded 30 to 120 (chosen) | .802 / .842 | 25.6 / 22.5 | .055 / .038 | .937 | .620 |
| below 90, order .5 | .810 / .853 | 29.1 / 24.5 | .097 / .058 | .931 | .606 |
| graded 30 to 90, order .5 | .791 / .832 | 23.5 / 21.5 | .029 / .016 | .927 | .630 |
| graded 30 to 120, order .5 | .800 / .843 | 25.1 / 22.6 | .050 / .037 | .935 | .615 |

The order term did not help by itself. Graded 30 to 90 gives the best angles but fewer touching pairs and less agreement with the references; with the order term it also leaves two holes. Differences of about .01 in agreement with the references are small. The variant was chosen on these totals, which include the unseen maps.

## Effect of the chosen variant

- Error rates unchanged: one region cut off (East Timor), one lone region on 33 maps, no holes; grouped and multi-tile results unchanged.
- Neighbor pairs touching 83.6% to 82.2%.
- Reference maps, totals over 11 maps: coastal regions without an open side 8 to 7, open side wrong 15 to 12, peninsula tips lost 20 to 10.
- Run time on 33 maps 28 s to 33 s; 432 regions 23 s to 29 s. Stability across seeds unchanged (31 of 35 maps identical).

## Figures

![states](fig_states.png)
![europe](fig_europe.png)
![africa](fig_africa.png)
![south america](fig_s-america.png)
![asia](fig_asia.png)
![north america](fig_n-america.png)
![new york](fig_ny.png)
![california](fig_ca.png)
![texas](fig_tx.png)
![florida](fig_fl.png)
![pennsylvania](fig_pa.png)

## Visible problems

- US states: DC sits between Virginia and North Carolina, so those two no longer touch.
- Asia: less agreement with the reference (.87 to .81 within one tile).

## Other tilings

There is no option; the scoring is fixed. The free angle is 180 degrees divided by the number of edge neighbors of a tile, and a pair counts as lost from 120 degrees.

Best direction available in the worst case (half the widest gap between a tile's neighbor directions) against the free angle used:

| tiling | neighbors | free angle | worst case | types where the worst case is more than 5 degrees above |
|---|---|---|---|---|
| square, hexagon, triangle | 4, 6, 3 | 45, 30, 60 | the same | none |
| quadrilateral (default parallelogram) | 4 | 45 | 60 | |
| isohedral, 6 neighbors (19 types) | 6 | 30 | 30 | 0 |
| isohedral, 4 neighbors (37) | 4 | 45 | 45 to 60 | 7 |
| isohedral, 3 neighbors (16) | 3 | 60 | 60 to 75 | 8 |
| isohedral, 5 neighbors, the pentagons (9) | 5 | 36 | 45 to 60 | 9 |

Layouts of US states, Europe and South Carolina counties together (scores only, no figures judged), 215 to graded:

| tiling | pairs touching | touching pairs over 60 degrees off | over 90 | lone regions |
|---|---|---|---|---|
| hexagon | .839 to .825 | .084 to .047 | 0 to 0 | 0 to 0 |
| square | .621 to .621 | .051 to .028 | 0 to .011 | 0 to 0 |
| triangle | .516 to .516 | .088 to .061 | 0 to .007 | 0 to 1 |
| quadrilateral | .632 to .607 | .106 to .064 | 0 to 0 | 0 to 0 |
| IH21 (pentagon) | .733 to .758 | .062 to .023 | .005 to .005 | 0 to 0 |
| IH28 (pentagon) | .740 to .737 | .076 to .033 | 0 to 0 | 0 to 1 |
| IH41 | .621 to .618 | .051 to .034 | 0 to 0 | 0 to 0 |
| IH88 | .523 to .516 | .128 to .109 | 0 to 0 | 0 to 0 |
| IH93 | .516 to .516 | .150 to .095 | 0 to 0 | 0 to 0 |

No region was cut off and no hole appeared on any tiling. Script: `tilings.py`.

## Stretched tiles

Rectangles of equal area and growing aspect ratio (US states, Europe, South Carolina counties; graded scoring). Side-by-side and stacked: neighbor pairs that lie mainly east-west or north-south in the input.

| tile aspect | distance unit | pairs touching | side-by-side | stacked | touching pairs over 60 degrees off | mean displacement (square root of tile area) | holes |
|---|---|---|---|---|---|---|---|
| 1:1 | short side | .618 | .603 | .633 | .034 | .59 | 0 |
| 1:2 | short side (as now) | .575 | .500 | .655 | .085 | .67 | 0 |
| 1:4 | short side (as now) | .488 | .336 | .647 | .237 | .68 | 3 |
| 1:2 | square root of area | .582 | .507 | .662 | .084 | .67 | 0 |
| 1:4 | square root of area | .530 | .418 | .647 | .159 | .78 | 0 |

A free angle per tile does not change rectangles: their four directions are evenly spaced. As proposed, a free angle that depends on the tile in use would also reward tiles with poor directions, since the same error would cost nothing there and something on a better tile. A free angle per pair of regions, the worst best-available angle over all tile orientations, avoids that.

![stretched, short side as unit](fig_elongated.png)
![stretched, square root of area as unit](fig_elongated_area.png)

Script: `elongated.py`.

## Checks

`make check` clean; 2142 tests passed, 2 skipped, 4 xfailed. Docs build not run locally.

Scripts: `../tile-quality/direction.py` and `variants.py`; `run_new.py`, `cmp_new.py` (from the 210 checkout), `figs.py`; values in `measures.txt` and `measures_step.txt`.

## Outcome (2026-12-06)

The graded direction scoring is part of carto-flow#215.
