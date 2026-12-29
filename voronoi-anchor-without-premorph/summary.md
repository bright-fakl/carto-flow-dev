---
title: "Voronoi anchor without premorph: 0.25 is not safe as a default yet"
date: 2026-12-28
kind: exploration
topic: voronoi
project: carto-flow
status: no-action
outcome: default unchanged; issue 532 closed as not planned (2026-12-28)
url: https://github.com/bright-fakl/carto-flow/issues/532
---

Question: can `generator_anchor=None` mean 0.25 whenever area control is on? Compared anchor 0 and 0.25 without `premorph`, one run per case. No code was changed.

**Result.** Area errors stay below 1 % and no cell is empty in any case. Three cases are clearly worse with 0.25:

- **Sphere, weighted world.** Cells are much less round, 143 of 176 points lie outside their cell (up to 6.4 cell sizes), and moving one country by about 1 km moves 137 to 147 cells by more than 0.1 cell sizes (up to 11). With anchor 0 this is 0 to 6 cells. Anchor 0.1 still moves 25 cells in two of three tries.
- **Topology repair without weights.** Every case tried (states, districts, flat world) stops as stalled and not converged, after 400 to 500 iterations. Anchor 0.1 also stalls on the states. With `premorph` both anchors converge.
- **Flat world, weighted.** Median roundness falls from 0.58 to 0.48 and 143 of 176 points lie outside their cell.

Without `premorph`, points outside their cells are common with 0.25 in every case and absent or rare with 0. In its favor, input neighbors stay together more often and most runs need fewer iterations.

Roundness is 4 pi area / perimeter squared, median over cells. A point is outside if its distance to the cell exceeds 1 % of the cell size (square root of the mean cell area). "Moved" counts cells that move more than 0.1 cell sizes after one region is shifted by about 1 km. Values are anchor 0 / anchor 0.25.

| Case | Roundness | Points outside (farthest) | Neighbors touching | Iterations | Moved |
|---|---|---|---|---|---|
| 49 states, equal | 0.83 / 0.79 | 0 / 13 (0.4) | 69 / 77 % | 37 / 41 | 0 / 0 |
| 49 states, population | 0.71 / 0.68 | 0 / 24 (0.4) | 52 / 68 % | 83 / 37 | 0 / 0 |
| 49 states, strongly uneven | 0.60 / 0.57 | 0 / 35 (0.9) | 32 / 57 % | 63 / 60 | 0 / 0 |
| 49 states, some weights zero | 0.68 / 0.69 | 0 / 17 (0.4) | 53 / 66 % | 54 / 52 | 0 / 0 |
| 50 states and DC with Alaska and Hawaii, population | 0.61 / 0.64 | 0 / 31 (2.2) | 46 / 61 % | 64 / 25 | 0 / 0 |
| The same with `prescale_components` | 0.70 / 0.68 | 0 / 24 (0.4) | 52 / 68 % | 83 / 37 | 0 / 0 |
| 432 districts, equal | 0.89 / 0.82 | 0 / 373 (1.9) | 53 / 59 % | 107 / 55 | 12 / 0 |
| 432 districts, strongly uneven | 0.70 / 0.64 | 0 / 367 (3.6) | 26 / 48 % | 411 / 59 | 61 / 0 |
| 432 districts, some weights zero | 0.88 / 0.82 | 0 / 323 (1.7) | 53 / 60 % | 115 / 77 | 0 / 0 |
| Elasticity 0.5, states | 0.72 / 0.70 | 0 / 10 (0.2) | 57 / 76 % | 67 / 37 | 0 / 0 |
| Adjacency spring 0.2, states | 0.76 / 0.69 | 0 / 22 (0.4) | 59 / 71 % | 69 / 29 | 11 / 0 |
| World flat, equal | 0.75 / 0.71 | 0 / 75 (1.4) | 48 / 57 % | 67 / 29 | 0 / 0 |
| World flat, population | 0.58 / 0.48 | 0 / 143 (2.4) | 33 / 47 % | 226 / 38 | 2 / 1 |
| World sphere, equal | 0.75 / 0.73 | 9 / 88 (1.2) | 60 / 62 % | 30 / 30 | 0 / 0 |
| World sphere, population | 0.63 / 0.46 | 13 / 143 (6.4) | 30 / 44 % | 30 / 30 | 1 / 147 |

Topology repair every 10 iterations:

| Case (no weights) | Largest area error | Iterations, stop | Run time |
|---|---|---|---|
| 49 states | 0.2 / 0.6 % | 37 settled / 500 stalled | 2 / 15 s |
| 432 districts | 0.2 / 0.1 % | 111 settled / 400 stalled | 80 / 268 s |
| World flat | 0.2 / 1.0 % | 77 settled / 400 stalled | 5 / 37 s |

Median distance from the input position barely changes on the districts (5.64 to 5.61 cell sizes, equal weights) and falls most on the weighted sphere (3.6 to 2.2). Several landmasses, with and without `prescale_components`, show nothing clearly worse.

For comparison, the current default with `premorph` (anchor 0.25) leaves 0 of 49 points outside on population-weighted states and 142 of 432 on strongly uneven districts (farthest 0.6 cell sizes).

Red dots are points outside their cell, joined to it by a red line in the zoom.

![States weighted by population](states.png)

![Districts](districts.png)

![World, flat, weighted by population](world-flat.png)

![World, sphere, weighted by population](world-sphere.png)
