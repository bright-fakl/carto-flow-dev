---
title: "Voronoi on flat maps: exact areas in every step, and what sensitivity remains"
description: Issue 521 and PR 524; main against the PR in sensitivity, run time, area errors and shape, where a run stops, and where the time goes on counties.
kind: pr
pr: 524
url: https://github.com/bright-fakl/carto-flow/pull/524
issue: 521
topic: voronoi
project: carto-flow
date: 2026-12-28
related: sphere-voronoi-sensitivity
---
Issue [521](https://github.com/bright-fakl/carto-flow/issues/521), PR [524](https://github.com/bright-fakl/carto-flow/pull/524).

## Result

- On states, world and districts, a move of the start points by 1 m now changes at most 0.12 % of the land (`main`:
  up to 10 %). The counties were not measured.
- A move by 1 km still changes about a quarter of the land on the congressional districts (`main`: a third).
  States change 2 % or less, the world by population 1 %.
- Every cell has its target area within 1 %, weighted or not.
- At most 0.2 % of the points lie outside their cells on the runs below, 1.1 % on the world maps.

## How a step works

Each iteration first solves the power offsets so that every cell has its target area (to 0.1 %), then moves every
generator to the centroid of its cell (with the anchor and springs, if set) and returns points that left the land.
The offsets move with their points. The run stops when the largest step stays below 1 % of the square root of the
mean cell area for 10 iterations, or when it has stopped falling (stalled, with a warning).

## Default settings

`main` runs 30 iterations; the PR runs until the points settle. 2 numba threads on a shared machine. World is
projected to EPSG:8857. "Outside" is the share of generator points outside their own cell; compactness is that of the
cell hulls (1 is a circle).

| input | iterations main / PR | time (s) main / PR | mean area error (%) main / PR | outside (%) main / PR | compactness main / PR |
|---|---|---|---|---|---|
| states | 30 / 37 | 1.3 / 0.7 | 5.6 / 0.034 | 0 / 0 | 0.85 / 0.85 |
| states by population | 30 / 83 | 0.9 / 1.4 | 0.0019 / 0.050 | 59 / 0 | 0.77 / 0.81 |
| world | 30 / 76 | 2.1 / 1.4 | 36 / 0.033 | 1.1 / 1.1 | 0.83 / 0.82 |
| world by population | 30 / 114 | 4.6 / 4.9 | 0.0001 / 0.022 | 90 / 1.1 | 0.50 / 0.73 |
| districts | 30 / 107 | 6.7 / 4.7 | 37 / 0.021 | 0.2 / 0 | 0.86 / 0.88 |
| districts by population | 30 / 119 | 7.3 / 5.0 | 0.014 / 0.020 | 98 / 0 | 0.77 / 0.87 |
| counties | 30 / 152 | 43 / 68 | 54 / 0.022 | 0.1 / 0.2 | - / 0.89 |
| counties by population | 30 / 679 | 346 / 218 | 15 / 0.0057 | 100 / 0.1 | - / 0.82 |

The largest single area error of the PR is 0.8 %. Peak memory of the process is about 0.48 GB on counties
(`main`: 0.65 GB, by population 1.8 GB).

## Sensitivity

Land that changes region when the start points are moved, one random move per value, default settings:

| input | 1 m (%) main / PR | 1 km (%) main / PR |
|---|---|---|
| states | 0.83 / 0.001 | 2.8 / 2.0 |
| states by population | 0.70 / 0.000 | 0.61 / 0.19 |
| world by population | 0.000 / 0.000 | 25 / 1.1 |
| districts | 6.6 / 0.12 | 33 / 25 |
| districts by population | 10 / 0.064 | 35 / 27 |

The counties were not measured for sensitivity with this version. The same input gives the same result again.

The 1 km changes are not an effect of stopping early or late: on a large map equal or nearly equal cells have many
stable arrangements, and a move of that size selects another one.

## Where to stop

Areas are exact after every step, so a stop on the area error cannot shorten a run. What can is how precisely the
points have to settle: the largest step, as a share of the square root of the mean cell area. 1 % is chosen.

| input | settle threshold | iterations | time (s) | compactness | 1 m (%) | 1 km (%) |
|---|---|---|---|---|---|---|
| states | 3 % | 20 | 0.6 | 0.85 | 0.002 | 2.3 |
| states | 1 % | 37 | 0.7 | 0.85 | 0.001 | 2.0 |
| states | 0.3 % | 216 | 1.7 | 0.85 | 0.001 | 20 |
| states by population | 3 % | 63 | 1.2 | 0.81 | 0.000 | 0.32 |
| states by population | 1 % | 83 | 1.4 | 0.81 | 0.000 | 0.19 |
| states by population | 0.3 % | 235 | 2.7 | 0.82 | 0.000 | 0.012 |
| districts | 3 % | 34 | 3.4 | 0.86 | 0.035 | 16 |
| districts | 1 % | 107 | 5.0 | 0.88 | 0.12 | 25 |
| districts | 0.3 % | 373 | 9.1 | 0.88 | 0.004 | 33 |
| districts by population | 3 % | 30 | 3.3 | 0.86 | 0.023 | 16 |
| districts by population | 1 % | 119 | 5.3 | 0.87 | 0.064 | 27 |
| districts by population | 0.3 % | 275 | 7.9 | 0.88 | 0.072 | 31 |
| counties | 3 % | 29 | 51 | 0.87 | | |
| counties | 1 % | 152 | 68 | 0.89 | | |
| counties | 0.3 % | 718 | 122 | 0.89 | | |
| counties by population | 3 % | 316 | 175 | 0.82 | | |
| counties by population | 1 % | 679 | 218 | 0.82 | | |
| counties by population | 0.3 % | not settled at 1000 | 290 | 0.82 | | |

## The stall rule

It stays. No default run above stalls, and counties by population no longer warns. It is still what ends runs whose
points cycle: topology repair with weights on states and world, and the elastic run with springs in the topology
how-to.

## Other settings

Checked on states, world and districts. All runs keep areas within 1 % and settle, except topology repair with weights
on states and world (stalled after 400 iterations).

| setting | effect of the change |
|---|---|
| elastic boundary, springs, adhesion | settle in 66 to 296 iterations |
| generator anchor | points stay outside their cells (51 to 86 %), as the anchor holds them away from the centroid; `main` 84 % or more |
| premorph | settles in about 25 iterations |
| topology repair | run time on districts is dominated by the repair itself, which is unchanged |
| zero weights | a region with zero weight keeps its generator where it is |
| geodesic distances | unchanged |
| `ExactBackend` | same cells as before at equal iteration counts, much faster; no equal-area solve |

`ExactBackend` with the automatic stop: states 176 iterations in 0.6 s (`main`, 30 iterations: 1.5 s), districts 803
in 3.7 s (6.1 s), world 295 in 0.7 s (1.8 s).

The area coefficient of variation is removed, on flat maps and on the sphere: `area_cv_tol`,
`metrics["initial_area_cv"]` and `metrics["final_area_cv"]` are gone, `convergence_history` and the history snapshots
(`max_step`) hold the largest step of each iteration, and `plot_convergence` and the animation titles show it. A breaking
change of 3.0. `weight_ramp_iters` has no effect, and `area_equalizer_rate` matters only as 0 without weights, which
gives plain Voronoi cells.

## Where the time goes on counties

One run each at default settings. The first two iterations, from an unrelaxed start, take 47 of 68 s without weights
and 88 of 218 s by population. After them a step builds about 6 to 15 diagrams.

| part | without weights (s) | by population (s) |
|---|---|---|
| convex hull (Qhull) | 26 | 88 |
| restoring empty cells, own code | 17 | 43 |
| measuring areas and centroids | 11 | 33 |
| ordering the cell vertices | 6 | 21 |
| sparse solve | 5 | 23 |
| everything else | 3 | 10 |
| total | 68 | 218 |
| diagrams built (of which while restoring cells) | 2966 (1535) | 10044 (3323) |

Building shapely objects takes under 0.5 s. A run time below one minute is a follow-up.

## Figures

Each figure: input, `main`, the PR; the lower row enlarges the red square.

![US states](states-unweighted.png)

![US states by population](states-weighted.png)

![World countries](world-unweighted.png)

![World countries by population](world-weighted.png)

![Congressional districts](districts-unweighted.png)

![Congressional districts by population](districts-weighted.png)

![Counties](counties-unweighted.png)

![Counties by population](counties-weighted.png)
