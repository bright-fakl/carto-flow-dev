---
pr: 215
title: "Tiles layout: one tile per region by annealing"
description: Draft on top of 210. Replaces the contact descent for single tiles with a shape-aware linear assignment and seeded simulated annealing with a graded direction score between neighbors; error rates over 49 inputs and figures.
kind: pr
topic: symbol
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/pull/215
branch: feat/tiles-single-assignment
base: feat/tiles-layout
related: tile-layout-pr, tile-references, tile-grouped, tile-direction
date: 2026-12-05 23:59
before: feat/tiles-layout (210); capacity-1 optimal transport followed by a contact descent, optional protect_contacts
after: feat/tiles-single-assignment (215, draft); shape-aware linear assignment, then simulated annealing (four seeded runs on threads) with graded direction
inputs: 11 maps used during design (8 with hand-drawn references), 22 further district and county maps not used in design, 16 grouped and multi-tile inputs; hexagon lattice.
---
## Change

Only the path with one tile per region changes; `tile_count` and `group_by` results are unchanged from 210.

1. Linear assignment on position and on which sides of a region face open water or the map edge.
2. Simulated annealing over tiles at most three steps from step 1. Terms: tile cost, lost borders (including the direction score below), false contacts, contacts between land masses, boxed-in coasts, enclosed unused land tiles, split land masses. Moves: one or two steps, next to a neighbor, with swaps and straight or turning pushes. Four runs of 50,000 moves per region on threads, best taken.

An integer program (`scipy.optimize.milp`, stopped at the root node) was the first version of this branch. It was far from the minimum of its own objective: on the same terms annealing reaches clearly lower values (Africa 63 to 41, Texas counties 157 to 51-56). New relative to the program: the enclosed-tile term, exact counting of land mass pieces instead of added cuts.

Direction: a touching pair of neighbors costs nothing while the line between its tiles is within half the angle between adjacent tile directions (30 degrees on hexagons) of the line between the region centroids. The cost then grows linearly in the cosine and equals a lost border from 120 degrees. The previous version of this branch was free below 90 degrees and counted a pair as lost above. Variants and other tilings: `../tile-direction/`.

## Error rates

Disconnected means outside the largest piece of its group (grouped, multi-tile) or land mass (one tile per region); a group with several separate land areas may have that many pieces. Lone: a region touching none of its true neighbors.

| inputs | layout | groups or land masses split | tiles disconnected | unplaced | lone regions | neighbor pairs kept | holes on land | total time (max) |
|---|---|---|---|---|---|---|---|---|
| 33 single-tile maps, 756 regions | 210 | 4/53 | 12 (1.59%) | 0 | 7 (0.95%) | 75.6% | 3 | 5 s (1.1) |
| | integer program | 1/53 | 1 (0.13%) | 0 | 2 (0.27%) | 80.8% | 3 | 51 s (6.5) |
| | annealing, free below 90 | 1/53 | 1 (0.13%) | 0 | 1 (0.14%) | 83.6% | 0 | 28 s (3.8) |
| | annealing, graded (this PR) | 1/53 | 1 (0.13%) | 0 | 1 (0.14%) | 82.2% | 0 | 33 s (4.1) |
| 8 group_by inputs, 1320 regions, 83 groups | tiles (210 = 215) | 0/83 | 0 | 0 | 21 (1.6%) | 63.5% | 0 | 4 s (1.7) |
| | tiles, compactness 1 | 1/83 | 1 (0.08%) | 0 | 32 (2.5%) | 59.8% | 0 | 5 s |
| | mosaic | 0/83 | 0 | 3 | 63 (4.9%) | 54.8% | 0 (14 over water) | 15 s |
| 8 tile_count inputs, 243 regions, 1171 tiles | tiles (210 = 215) | 0/243 | 0 | 0 | 7 (3.0%) | 72.8% | 1 | 2 s |
| | tiles, compactness 1 | 1/243 | 1 (0.09%) | 0 | 1 (0.4%) | 73.6% | 0 | 3 s |
| | mosaic | 0/243 | 0 | 0 | 6 (2.5%) | 69.0% | 0 (3 over water) | 6 s |

The disconnected tile on the single-tile maps is East Timor, which does not touch Indonesia.

## Run time and stability

| regions | 210 | integer program | annealing, free below 90 | annealing, graded |
|---|---|---|---|---|
| about 50 (US states) | about 1 s | 3-4 s | 2-4 s | 2-4 s |
| 254 (Texas counties) | few s | 101 s | 10-15 s | 14 s |
| 432 (districts, ungrouped) | few s | 172 s | 23 s | 29 s |

The first run after installation compiles the kernel (about 7 s once). Times are on 16 cores; with one core the four runs follow each other.

Stability (graded): repeating the whole layout with three other sets of random seeds gave identical tiles on 31 of 35 maps. Mean share of identical tiles 97%; large maps (about 90 regions and more) vary between seed sets.

On the 22 maps not used in design, neighbor pairs kept: 210 79.2%, free below 90 85.5%, graded 84.2%; graded has no lone region, no region cut off and no hole.

## Run time at 20,000 moves per region

The last commit lowers the moves per region from 50,000 to 20,000, finds bridges in one depth-first search (the previous method grew with the cube of the number of regions), speeds up coast sampling and contact weights, and counts the pieces of a land mass only for moves that can pass. Apart from the move count the layouts are identical (checked on the 33 maps). The tables above under "Run time and stability" describe the version before this commit; the reference tables are updated.

| input | before | after |
|---|---|---|
| 33 single-tile maps, total | 33 s | about 18 s |
| US states | 2-4 s | 2.3 s |
| 250 counties | 13 s | 6 s |
| 432 districts | 29 s | 13 s |
| 500 counties | 29 s | 12 s |
| 900 counties | 50 s | 21 s |
| 1800 counties | not measured | 43 s |
| 2400 counties | not measured | 80 s |
| 3100 counties | over 300 s | not re-run after the last change |

On the 33 maps the split land masses, cut-off regions, lone regions, holes and share of touching pairs are unchanged; the layouts of Europe and the Washington counties differ. Over four seed sets 29 of 33 maps gave identical tiles (mean share 97%). On 432 districts three seed sets kept 769, 763 and 757 pairs with 2, 0 and 2 holes (50,000 moves: 758, 764 and 761 with 2, 2 and 0). On 500 counties and below 10,000 moves the results were clearly worse, so the budget was not lowered further.

![europe](fig_speed_europe.png)
![Washington counties](fig_speed_co_Washington.png)
![432 districts](fig_speed_districts.png)
![500 counties](fig_speed_counties500.png)

## Shorter annealing schedule, faster setup and a penalty table

Three further commits:

1. Each run takes 12,000 tried moves per region instead of 20,000 and ends at the temperature that the 20,000-move schedule had after 60% of its moves (new best layouts are rare below it).
2. Setup: coasts are tested only against nearby regions with prepared geometries, tiles fully inside or outside a land mass need no intersection, and shared borders are measured on threads. Layouts identical on 33 maps and 250 and 500 counties.
3. The annealing keeps the lost border weights of the current layout in a table. Layouts identical on the same 35; 7 to 10% less time per move.

Run time of a layout on 16 cores. Counties are the first N by x position.

| input | before the three commits | after |
|---|---|---|
| 33 maps, total | 17.6 s | 10.8 s |
| 250 counties | 6.4 s | 4.0 s |
| 500 counties | 12.3 s | 7.3 s |
| 900 counties | 21 s | 12 s |
| 1800 counties | 43 s | 27 s |

Effect of the shorter schedule on layouts: 33 of 35 are identical. Over four seed sets on 250 and 500 counties the mean energy and neighbor pairs kept are the same within 0.5 energy units and 0.3 pairs.

| map | regions that change tile | pairs touching | false contacts | holes | energy (lower is better; relative to the start) |
|---|---|---|---|---|---|
| US states | 6 | 89 to 91 of 107 | 20 to 18 | 0 | -56.06 to -55.82 |
| 500 counties | 11 | 1032 of 1336, 13 lost and 13 regained | 301 to 299 | 10 to 8 | -417.8 to -416.9 |

By the layout's own energy both changed maps are slightly worse; the counts shown are not what the energy weights. US states: Virginia moves southeast of West Virginia; Virginia-Maryland, Virginia-North Carolina, North Carolina-Georgia, North Carolina-Tennessee and Georgia-Tennessee touch; Alabama-Tennessee, Kentucky-Virginia and Tennessee-Virginia no longer do. Over 24 seeds both schedules find the same lowest energy, -56.06.

With other random seeds, 29 of 33 maps give identical tiles (mean share 97%): the states, Europe and the Washington and South Carolina counties vary.

![states](fig_stop_states.png)
![500 counties](fig_stop_counties500.png)

Reference-map tables below were computed before these commits; the US states entries were not recomputed.

## Reference maps

Each cell: 210 / integer program / annealing free below 90 / annealing graded. Rules: lost landmass connection - landmass split - contacts between landmasses - contacts between opposite regions.

| map | holes | boxed/side/tips lost | touch | false contacts | rules | within one tile of references |
|---|---|---|---|---|---|---|
| states | 0 / 1 / 0 / 0 | 5-6-5 / 1-2-4 / 1-2-3 / 2-2-0 | 0.79 / 0.82 / 0.84 / 0.83 | 30 / 21 / 22 / 20 | 0/0/0/2 / 0/0/0/0 / 0/0/0/0 / 0/0/0/1 | 0.98 / 0.98 / 0.94 / 0.94 |
| europe | 0 / 0 / 0 / 0 | 2-2-2 / 1-1-0 / 2-3-2 / 0-0-0 | 0.77 / 0.77 / 0.82 / 0.77 | 20 / 17 / 15 / 16 | 1/1/3/2 / 0/0/1/0 / 0/0/0/0 / 0/0/0/1 | 0.92, 0.92 / 0.92, 0.95 / 0.89, 0.92 / 0.95, 0.92 |
| africa | 1 / 0 / 0 / 0 | 1-1-3 / 0-0-2 / 0-0-2 / 0-0-1 | 0.73 / 0.76 / 0.79 / 0.77 | 37 / 34 / 31 / 32 | 0/0/1/5 / 0/0/0/3 / 0/0/0/0 / 0/0/0/0 | 0.96, 0.92 / 0.94, 0.96 / 0.98, 1.00 / 0.98, 0.98 |
| s-america | 0 / 0 / 0 / 0 | 1-1-2 / 0-0-1 / 0-0-1 / 0-0-1 | 0.70 / 0.78 / 0.78 / 0.78 | 7 / 2 / 2 / 2 | 0/0/0/1 / 0/0/0/0 / 0/0/0/0 / 0/0/0/0 | 1.00 / 1.00 / 1.00 / 1.00 |
| asia | 0 / 0 / 0 / 0 | 6-9-9 / 3-4-2 / 2-5-6 / 1-5-4 | 0.72 / 0.67 / 0.75 / 0.75 | 35 / 37 / 25 / 24 | 2/2/6/6 / 1/1/1/0 / 1/1/0/2 / 1/1/0/2 | 0.85 / 0.89 / 0.87 / 0.81 |
| n-america | 1 / 0 / 0 / 0 | 2-6-6 / 0-0-0 / 0-0-0 / 0-0-0 | 0.75 / 1.00 / 1.00 / 1.00 | 18 / 11 / 13 / 13 | 2/2/15/3 / 0/0/7/0 / 0/0/8/0 / 0/0/8/0 | 0.83 / 0.94 / 0.83 / 0.89 |
| ny | 0 / 0 / 0 / 0 | 1-2-2 / 0-1-1 / 1-3-1 / 1-2-1 | 0.60 / 0.87 / 0.91 / 0.89 | 28 / 11 / 14 / 11 | 0/0/0/4 / 0/0/0/0 / 0/0/0/0 / 0/0/0/0 | 0.78 / 0.96 / 0.96 / 0.96 |
| ca | 0 / 0 / 0 / 0 | 3-3-3 / 0-1-2 / 1-1-1 / 1-1-0 | 0.70 / 0.74 / 0.81 / 0.78 | 36 / 30 / 24 / 27 | 1/0/0/7 / 0/0/0/1 / 0/0/0/1 / 0/0/0/1 | 0.83 / 0.89 / 0.89 / 0.94 |
| tx | 0 / 0 / 0 / 0 | 0-0-2 / 1-1-1 / 1-1-1 / 1-1-0 | 0.62 / 0.72 / 0.76 / 0.76 | 25 / 19 / 16 / 16 | 1/1/0/5 / 0/0/0/0 / 0/0/0/1 / 0/0/0/1 |  |
| fl | 0 / 0 / 0 / 0 | 0-0-2 / 0-0-1 / 0-0-1 / 0-0-1 | 0.69 / 0.76 / 0.85 / 0.85 | 17 / 10 / 7 / 7 | 1/0/0/2 / 0/0/0/0 / 0/0/0/1 / 0/0/0/1 |  |
| pa | 0 / 0 / 0 / 0 | 0-0-2 / 0-0-1 / 0-0-2 / 0-0-2 | 0.83 / 0.89 / 0.92 / 0.92 | 6 / 5 / 3 / 3 | 0/0/0/1 / 0/0/0/0 / 0/0/0/0 / 0/0/0/0 |  |

Totals over the 11 maps:

| | 210 | integer program | free below 90 | graded |
|---|---|---|---|---|
| boxed-in coasts | 21 | 6 | 8 | 6 |
| coasts open on the wrong side | 30 | 10 | 15 | 11 |
| peninsula tips lost | 38 | 15 | 20 | 10 |
| regions within one tile of the 10 references (mean) | 89.9% | 94.3% | 92.8% | 93.7% |
| contact overlap with the references (mean) | .55 | .59 | .61 | .61 |

All references were started from an earlier prototype layout.

## Figures

Panels: original, before (210), integer program, annealing free below 90, annealing with graded direction (this PR), hand-drawn references.

![states](fig_states.png)
![europe](fig_europe.png)
![africa](fig_africa.png)
![s-america](fig_s-america.png)
![asia](fig_asia.png)
![n-america](fig_n-america.png)
![ny](fig_ny.png)
![ca](fig_ca.png)
![tx](fig_tx.png)
![fl](fig_fl.png)
![pa](fig_pa.png)

## Where graded is worse than an earlier version

- Neighbor pairs touching on the 33 maps: 82.2% against 83.6% (free below 90).
- US states: DC sits between Virginia and North Carolina, which no longer touch.
- Asia: agreement with the reference drops (87% to 81% within one tile); Cyprus and North Cyprus sit farther from Lebanon; East Timor moves farther from Indonesia.
- Against the integer program: North America 89% within one tile of the reference against 94%; Asia 81% against 89% and more lost peninsula tips (2 to 4).

Better than free below 90: Great Britain sits beside Ireland; Maine, Florida and Estonia stick out.

## Limits

- Term weights are those of the earlier study; the enclosed-tile weight (10) and split weight (20) were set once and not tuned. The direction scheme was chosen among seven variants on totals that include the maps not used in design.
- Large maps (about 90 regions and more) depend on the random draw.
- The 22 further maps have no references and were measured by scores, not judged from figures.
- The free angle is derived from the tile degree. It matches the tile directions on squares, hexagons, triangles and the six-neighbor isohedral types; it is narrower than the best available direction on pentagons and some three- and four-neighbor types. Elongated tiles give poorer results (`../tile-direction/`).

## Checks

`make check` clean; 2151 tests passed, 2 skipped, 4 xfailed. Docs build not run locally.

Scripts: `run_new.py`, `cmp_new.py` (run from the 210 checkout), `figs.py`; values in `measures.txt` (graded), `measures_step.txt` (free below 90) and `measures_milp.txt`. Error rates, run time and stability: `../tile-quality/`.
