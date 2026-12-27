---
title: "Voronoi on the sphere: small input differences changed the cells completely"
description: Cause and fix of issue 507, sensitivity before and after, run time, memory, area errors and what remains.
kind: pr
pr: 517
url: https://github.com/bright-fakl/carto-flow/pull/517
issue: 507
topic: voronoi
project: carto-flow
date: 2026-12-27
related: sphere-output-valid
---
Issue [507](https://github.com/bright-fakl/carto-flow/issues/507), PR [517](https://github.com/bright-fakl/carto-flow/pull/517).

## Cause

1. **Steps by the sign of the error.** In every iteration the factors of the cells moved in 20 steps whose direction was the sign of the area error and whose length grew or halved. The result depended on the path of those steps: one flipped sign changed all later steps. This was the main source.
2. **A grid of points.** Areas and cell middles were counted on grid points, so they changed in jumps, most for cells with few points. With exact factors but middles from the grid, a move of 1 m still moved generators of the world by up to 60 km.

## Fix

- Every iteration solves the factors on the exact cells with a damped Newton method: a step is taken only if no cell loses its land. Cells that this cannot move (land that is only an island) are fitted one at a time, as before. The planar raster method also ends with an exact Newton solve.
- Each generator moves to the exact middle of its cell, computed with the area from the same boundary arcs.
- The derivative of the areas is stored sparse. The grid and `SphereBackend.resolution` are removed.

## Sensitivity

Share of the land that belongs to another region after the start points are moved (normally distributed, with the given standard deviation in each direction).

![Sensitivity before and after](sensitivity.png)

| input | 1 m | 100 m | 1 km | 10 km | 100 km |
|---|---|---|---|---|---|
| US states, before | 7.2 | 34 | 22 | 33 | 59 |
| US states, after | 0.0 | 0.3 | 4.4 | 26 | 53 |
| US states by population, before | 4.1 | 16 | 24 | 22 | 39 |
| US states by population, after | 0.0 | 0.0 | 0.1 | 1.0 | 47 |
| countries, before | 0.0 | 64 | 55 | 59 | 72 |
| countries, after | 0.0 | 0.0 | 0.2 | 5.0 | 40 |
| countries by population, before | 0.0 | 43 | 40 | 42 | 63 |
| countries by population, after | 0.0 | 0.1 | 2.8 | 31 | 45 |

| input (1 km, 10 km) | before | after |
|---|---|---|
| congressional districts | 74, 73 | 11, 45 |
| congressional districts by population | 76, 76 | 14, 44 |
| counties by population (1 km) | 69 | 45 |

Weights multiplied by 1 plus noise of the given standard deviation:

| input | 0.01 % before / after | 1 % before / after |
|---|---|---|
| US states | 1.5 / 0.0 | 20 / 1.7 |
| US states by population | 2.1 / 0.0 | 13 / 1.6 |
| countries | 0.0 / 0.0 | 62 / 3.9 |
| countries by population | 36 / 0.2 | 48 / 16 |

## Figures

Each figure shows the input, the cells, and the cells after the start points are moved by 1 km. Hatched land belongs to another region than without the move.

![US states](states.png)

![US states by population](states-weighted.png)

![World countries](world.png)

![World countries by population](world-weighted.png)

![Congressional districts by population](districts.png)

![Congressional districts, zoomed](districts-zoom.png)

## Run time, memory, area errors

Default settings, 30 iterations, 2 numba threads, one machine, compiled functions already cached. All runs converged. Area errors are the mean and maximum in percent (tolerance 1 %). Peak memory is that of the whole process.

| input | regions | time before / after (s) | peak memory before / after (MB) | error before | error after |
|---|---|---|---|---|---|
| US states | 49 | 5.8 / 5.3 | 669 / 657 | 0.10 / 0.25 | 0.003 / 0.01 |
| US states by population | 49 | 7.2 / 2.7 | 667 / 656 | 0.001 / 0.02 | 0.001 / 0.01 |
| countries | 177 | 7.7 / 9.9 | 696 / 695 | 0.02 / 0.22 | 0.000 / 0.01 |
| countries by population | 177 | 5.8 / 29 | 695 / 693 | 0.001 / 0.04 | 0.000 / 0.01 |
| districts | 432 | 26 / 15 | 683 / 670 | 0.001 / 0.01 | 0.001 / 0.01 |
| districts by population | 432 | 21 / 15 | 683 / 667 | 0.001 / 0.10 | 0.002 / 0.01 |
| counties | 3108 | 315 / 124 | 927 / 686 | 0.001 / 0.12 | 0.000 / 0.00 |
| counties by population | 3108 | 510 / 363 | 857 / 686 | 0.000 / 0.01 | 0.000 / 0.01 |

The weighted world is five times slower: its targets differ by six orders of magnitude, and each Newton solve needs about 25 evaluations of the cells because a tiny cell limits the length of the step.

The continents by population missed their areas before (mean error 129 %) and reach them now (0.07 %).

## What remains

The remaining sensitivity comes from Lloyd relaxation itself, not from the solve:

- A tolerance of 1e-8 instead of 1e-4 for the areas in each iteration changes the result by 0.001 % of the land and the 1 km sensitivity not at all (districts by population: 13.58 % both).
- The difference grows with the number of iterations (districts by population, 1 km): 5 iterations 5.6 %, 10: 8.0 %, 30: 14 %, 100: 21 %. Each step is continuous, but where two arrangements are both stable, the difference is amplified until one of them is taken.
- It is largest where the move is not small compared with the cells (counties: cells some tens of kilometers across).
- For comparison, the planar raster method changes 2.8 % (states), 0.6 % (states by population) and 36 % (districts by population) of the land for a 1 km move.

So small input differences can still change the arrangement, and no solver accuracy removes that. Ways to reduce it that change what the method computes, and were not tried here: an anchor that holds generators near their starts (`generator_anchor`), or fewer iterations.
