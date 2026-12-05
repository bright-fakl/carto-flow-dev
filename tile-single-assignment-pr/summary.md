---
pr: 215
title: "Tiles layout: one tile per region by annealing"
description: Draft on top of 210. Replaces the contact descent for single tiles with a shape-aware linear assignment and seeded simulated annealing (an integer program was tried first); error rates over 49 inputs and figures.
kind: pr
topic: symbol
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/pull/215
branch: feat/tiles-single-assignment
base: feat/tiles-layout
related: tile-layout-pr, tile-references, tile-grouped
date: 2026-12-05 12:00
before: feat/tiles-layout (210); capacity-1 optimal transport followed by a contact descent, optional protect_contacts
after: feat/tiles-single-assignment (215, draft); shape-aware linear assignment, then simulated annealing (four seeded runs on threads)
inputs: 11 maps used during design (8 with hand-drawn references), 22 further district and county maps not used in design, 16 grouped and multi-tile inputs; hexagon lattice.
---
## Change

Only the path with one tile per region changes; `tile_count` and `group_by` results are unchanged from 210.

1. Linear assignment on position and on which sides of a region face open water or the map edge.
2. Simulated annealing over tiles at most three steps from step 1. Terms: tile cost, lost borders, false contacts, contacts between land masses, boxed-in coasts, enclosed unused land tiles, split land masses. Moves: one or two steps, next to a neighbor, with swaps and straight or turning pushes. Four runs of 50,000 moves per region on threads, best taken.

An integer program (`scipy.optimize.milp`, stopped at the root node) was the first version of this branch. It was far from the minimum of its own objective: on the same terms annealing reaches clearly lower values (Africa 63 to 41, Texas counties 157 to 51-56). New relative to the program: the enclosed-tile term, exact counting of land mass pieces instead of added cuts.

## Error rates

Disconnected means outside the largest piece of its group (grouped, multi-tile) or land mass (one tile per region); a group with several separate land areas may have that many pieces. Lone: a region touching none of its true neighbors.

| inputs | layout | groups or land masses split | tiles disconnected | unplaced | lone regions | neighbor pairs kept | holes on land | total time (max) |
|---|---|---|---|---|---|---|---|---|
| 33 single-tile maps, 756 regions | 210 | 4/53 | 12 (1.59%) | 0 | 7 (0.95%) | 75.6% | 3 | 5 s (1.1) |
| | integer program | 1/53 | 1 (0.13%) | 0 | 2 (0.27%) | 80.8% | 3 | 51 s (6.5) |
| | annealing | 1/53 | 1 (0.13%) | 0 | 1 (0.14%) | 83.6% | 0 | 28 s (3.8) |
| 8 group_by inputs, 1320 regions, 83 groups | tiles (210 = 215) | 0/83 | 0 | 0 | 21 (1.6%) | 63.5% | 0 | 4 s (1.7) |
| | tiles, compactness 1 | 1/83 | 1 (0.08%) | 0 | 32 (2.5%) | 59.8% | 0 | 5 s |
| | mosaic | 0/83 | 0 | 3 | 63 (4.9%) | 54.8% | 0 (14 over water) | 15 s |
| 8 tile_count inputs, 243 regions, 1171 tiles | tiles (210 = 215) | 0/243 | 0 | 0 | 7 (3.0%) | 72.8% | 1 | 2 s |
| | tiles, compactness 1 | 1/243 | 1 (0.09%) | 0 | 1 (0.4%) | 73.6% | 0 | 3 s |
| | mosaic | 0/243 | 0 | 0 | 6 (2.5%) | 69.0% | 0 (3 over water) | 6 s |

The disconnected tile on the single-tile maps is East Timor, which does not touch Indonesia.

## Run time and stability

| regions | 210 | integer program | annealing |
|---|---|---|---|
| about 50 (US states) | about 1 s | 3-4 s | 2-4 s |
| 254 (Texas counties) | few s | 101 s | 10-15 s |
| 432 (districts, ungrouped) | few s | 172 s | 23 s |

The first run after installation compiles the kernel (about 7 s once). Times are on 16 cores; with one core the four runs follow each other.

Stability: repeating the whole layout with three other sets of random seeds gave identical tiles on 31 of 35 maps (all up to 36 regions and most up to 53). Mean share of identical tiles 97%; Ohio counties (88) 62%, Texas counties (254) 66%.

## Reference maps

Each cell: 210 / integer program / annealing. Rules: lost landmass connection - landmass split - contacts between landmasses - contacts between opposite regions.

| map | holes | boxed/side/tips lost | touch | false contacts | rules | within one tile of references |
|---|---|---|---|---|---|---|
| states | 0 / 1 / 0 | 5-6-5 / 1-2-4 / 1-2-3 | 0.79 / 0.82 / 0.84 | 30 / 21 / 22 | 0/0/0/2 / 0/0/0/0 / 0/0/0/0 | 0.98 / 0.98 / 0.94 |
| europe | 0 / 0 / 0 | 2-2-2 / 1-1-0 / 2-3-2 | 0.77 / 0.77 / 0.82 | 20 / 17 / 15 | 1/1/3/2 / 0/0/1/0 / 0/0/0/0 | 0.92, 0.92 / 0.92, 0.95 / 0.89, 0.92 |
| africa | 1 / 0 / 0 | 1-1-3 / 0-0-2 / 0-0-2 | 0.73 / 0.76 / 0.79 | 37 / 34 / 31 | 0/0/1/5 / 0/0/0/3 / 0/0/0/0 | 0.96, 0.92 / 0.94, 0.96 / 0.98, 1.00 |
| s-america | 0 / 0 / 0 | 1-1-2 / 0-0-1 / 0-0-1 | 0.70 / 0.78 / 0.78 | 7 / 2 / 2 | 0/0/0/1 / 0/0/0/0 / 0/0/0/0 | 1.00 / 1.00 / 1.00 |
| asia | 0 / 0 / 0 | 6-9-9 / 3-4-2 / 2-5-6 | 0.72 / 0.67 / 0.75 | 35 / 37 / 25 | 2/2/6/6 / 1/1/1/0 / 1/1/0/2 | 0.85 / 0.89 / 0.87 |
| n-america | 1 / 0 / 0 | 2-6-6 / 0-0-0 / 0-0-0 | 0.75 / 1.00 / 1.00 | 18 / 11 / 13 | 2/2/15/3 / 0/0/7/0 / 0/0/8/0 | 0.83 / 0.94 / 0.83 |
| ny | 0 / 0 / 0 | 1-2-2 / 0-1-1 / 1-3-1 | 0.60 / 0.87 / 0.91 | 28 / 11 / 14 | 0/0/0/4 / 0/0/0/0 / 0/0/0/0 | 0.78 / 0.96 / 0.96 |
| ca | 0 / 0 / 0 | 3-3-3 / 0-1-2 / 1-1-1 | 0.70 / 0.74 / 0.81 | 36 / 30 / 24 | 1/0/0/7 / 0/0/0/1 / 0/0/0/1 | 0.83 / 0.89 / 0.89 |
| tx | 0 / 0 / 0 | 0-0-2 / 1-1-1 / 1-1-1 | 0.62 / 0.72 / 0.76 | 25 / 19 / 16 | 1/1/0/5 / 0/0/0/0 / 0/0/0/1 |  |
| fl | 0 / 0 / 0 | 0-0-2 / 0-0-1 / 0-0-1 | 0.69 / 0.76 / 0.85 | 17 / 10 / 7 | 1/0/0/2 / 0/0/0/0 / 0/0/0/1 |  |
| pa | 0 / 0 / 0 | 0-0-2 / 0-0-1 / 0-0-2 | 0.83 / 0.89 / 0.92 | 6 / 5 / 3 | 0/0/0/1 / 0/0/0/0 / 0/0/0/0 |  |

Mean over the 10 references, share of regions within one tile: 210 .90, integer program .94, annealing .93; contact overlap .55, .59, .61. All references were started from an earlier prototype layout.

## Figures

Panels: original, before (210), integer program, annealing, hand-drawn references.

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

## Where it is worse than the integer program

- Asia: more lost peninsula tips (2 to 6); the United Arab Emirates sits between Kuwait and Afghanistan instead of by Oman.
- Europe: coastal sides worse (1-1-0 to 2-3-2); Great Britain sits above Ireland, not beside it.
- North America: islands rearranged, 83% within one tile of the reference against 94%.
- Africa: Morocco sticks up one tile.

## Limits

- Term weights are those of the earlier study; the new enclosed-tile weight (10) and split weight (20) were set once and not tuned on these maps.
- Large maps (90 regions and more) still depend on the random draw.
- The 22 further maps have no references and were measured by scores, not judged from figures.

## Checks

`make check` clean; 2137 tests passed, 2 skipped, 4 xfailed. Docs build not run locally.

Scripts: `run_new.py`, `cmp_new.py` (run from the 210 checkout), `figs.py`; values in `measures.txt` and `measures_milp.txt`. Error rates, run time and stability: `../tile-quality/`.
