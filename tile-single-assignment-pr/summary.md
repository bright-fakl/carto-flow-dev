---
pr: 215
title: "Tiles layout: one tile per region by an integer program"
description: Draft on top of 210. Replaces the contact descent for single tiles with a shape-aware linear assignment and a small integer program; before/after figures on 8 reference scenarios and 3 holdout maps.
kind: pr
topic: symbol
project: carto-flow
url: https://github.com/bright-fakl/carto-flow/pull/215
branch: feat/tiles-single-assignment
base: feat/tiles-layout
related: tile-layout-pr, tile-references, tile-grouped
date: 2026-12-04 22:00
before: feat/tiles-layout (210); capacity-1 optimal transport followed by a contact descent, optional protect_contacts
after: feat/tiles-single-assignment (215, draft); shape-aware linear assignment, then scipy.optimize.milp over one-step candidates
inputs: US states (49), New York and California congressional districts, Africa, South America, Europe, Asia, North America (the 8 maps with hand-drawn references); Texas, Florida and Pennsylvania districts without references; hexagon lattice.
---
## Change

Only the path with one tile per region changes. `tile_count` and `group_by` results are identical to 210 on six cases.

1. Linear assignment on position and on which sides of a region face open water or the map edge.
2. Integer program over tiles at most one step from that assignment: lost borders, lost landmass connections, contacts between far regions or different landmasses, boxed-in coasts, split landmasses.

`protect_contacts` and `tiles/_descent.py` are removed.

## Measures

Boxed/side/tips lost: coastal regions without open side, with the open side wrong, peninsula tips lost. Rules: lost landmass connection / landmass split / contacts between landmasses / contacts between opposite regions. Within one tile: share of regions within one step of a hand-drawn reference (two values where there are two references).

| map | boxed/side/tips, 210 to 215 | touch | false contacts | rules, 210 to 215 | within one tile, 215 |
|---|---|---|---|---|---|
| states | 5/6/5 to 1/2/4 | .79 to .82 | 30 to 21 | 0/0/0/2 to 0/0/0/0 | .98 |
| europe | 2/2/2 to 1/1/0 | .77 to .77 | 20 to 17 | 1/1/3/2 to 0/0/1/0 | .92, .95 |
| africa | 1/1/3 to 0/0/2 | .73 to .76 | 37 to 34 | 0/0/1/5 to 0/0/0/3 | .94, .96 |
| s-america | 1/1/2 to 0/0/1 | .70 to .78 | 7 to 2 | 0/0/0/1 to 0/0/0/0 | 1.00 |
| asia | 6/9/9 to 3/4/2 | .72 to .67 | 35 to 37 | 2/2/6/6 to 1/1/1/0 | .89 |
| n-america | 2/6/6 to 0/0/0 | .75 to 1.00 | 18 to 11 | 2/2/15/3 to 0/0/7/0 | .94 |
| ny | 1/2/2 to 0/1/1 | .60 to .87 | 28 to 11 | 0/0/0/4 to 0/0/0/0 | .96 |
| ca | 3/3/3 to 0/1/2 | .70 to .74 | 36 to 30 | 1/0/0/7 to 0/0/0/1 | .89 |
| tx | 0/0/2 to 1/1/1 | .62 to .72 | 25 to 19 | 1/1/0/5 to 0/0/0/0 | |
| fl | 0/0/2 to 0/0/1 | .69 to .76 | 17 to 10 | 1/0/0/2 to 0/0/0/0 | |
| pa | 0/0/2 to 0/0/1 | .83 to .89 | 6 to 5 | 0/0/0/1 to 0/0/0/0 | |

Mean over the 10 reference maps: within one tile .90 (210) to .94 (215); contact overlap .55 to .59. All references were started from an earlier prototype layout, which biases closeness toward prototypes derived from it.

## Figures

Panels: original, before (210), after (215), study prototype (b), hand-drawn references.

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

## Defects visible after the change

- US states: a one-tile hole between Missouri and Kentucky.
- Africa: Egypt no longer touches Libya and sticks out with a notch beside it.
- Asia: one lost landmass connection, one landmass in two pieces; touching share lower than before.
- The figures differ from the prototype (b) on several maps (europe, africa, asia, ny, ca, fl), see below.

## Cost and limits

- Run time 0.5 to 6 s up to about 90 regions; Texas counties (254) 101 s; 432 districts without grouping 172 s; a few seconds before.
- The integer program stops at the root node and is not solved to optimality. Rows are sorted before solving, so row order has no effect, but permuting the solver input changed 20 to 50 % of the tiles on larger maps with similar objective values. Raising the node limit to 100 or 2000 did not remove this reliably. A local search after the program is a possible follow-up.
- 211 (hole limit and anchors) builds on the removed descent and needs rework.

## Checks

`make check` clean; 2134 tests passed, 2 skipped, 4 xfailed. Docs build not run locally.

Scripts: `run_new.py` (run from the 215 checkout), `cmp_new.py` (run from the 210 checkout), `figs.py`; values in `measures.txt`.
