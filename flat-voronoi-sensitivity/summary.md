---
title: "Voronoi on flat maps: small input differences changed a part of the cells"
description: Causes and fix of issue 521, sensitivity before and after, run time, memory, area errors and what remains.
kind: pr
pr: 524
url: https://github.com/bright-fakl/carto-flow/pull/524
issue: 521
topic: voronoi
project: carto-flow
date: 2026-12-27
related: sphere-voronoi-sensitivity
---
Issue [521](https://github.com/bright-fakl/carto-flow/issues/521), PR [524](https://github.com/bright-fakl/carto-flow/pull/524).

## Causes

1. **A grid of pixels.** `RasterBackend` counted the area and the middle of each cell on pixels, so both changed in
   jumps. This is why a move of 1 m changed up to 10 % of the land.
2. **Steps past the centroid.** Each iteration moved a generator up to 1.9 times the way to the centroid of its cell
   (`"overrelax"`), which enlarged small differences.

The final solve for weighted areas was already exact. `ExactBackend` measures exactly too: a move of 1 m leaves its
result unchanged (states, world, districts).

## Fix

- With Euclidean distances, area and centroid are computed on the clipped cell polygons. A numba kernel does this; it
  agrees with GEOS to 1e-13. Cells of unweighted runs are exact polygons instead of traced pixels.
- `RasterBackend` uses plain Lloyd steps (to the centroid).
- Geodesic distances keep the grid. `ExactBackend` is unchanged: plain steps helped it in one input and not in others.

Share of each change, land changing region for a move of 1 km and 10 km, both with exact measurement, mean of three
random moves:

| input | 1 km, steps 1.9 | 1 km, plain | 10 km, steps 1.9 | 10 km, plain |
|---|---|---|---|---|
| states | 1.1 | 3.1 | 24 | 23 |
| states by population | 0.8 | 0.2 | 19 | 7.6 |
| world | 7.2 | 2.3 | 28 | 16 |
| world by population | 11 | 8.5 | 31 | 15 |
| districts | 26 | 18 | 53 | 49 |
| districts by population | 27 | 17 | 55 | 50 |

## Sensitivity, before and after

Share of the land that belongs to another region after the start points are moved (normally distributed, with the
given standard deviation in each direction; one random move per value). Before is `main`.

| input | 1 m | 100 m | 1 km | 10 km | 100 km |
|---|---|---|---|---|---|
| states, before | 0.8 | 1.9 | 2.8 | 34 | 42 |
| states, after | 0.0 | 0.5 | 3.3 | 28 | 48 |
| states by population, before | 0.7 | 3.0 | 0.6 | 17 | 41 |
| states by population, after | 0.0 | 0.0 | 0.1 | 3.8 | 46 |
| world, before | 0.0 | 3.0 | 20 | 24 | 49 |
| world, after | 0.0 | 0.2 | 1.5 | 15 | 48 |
| world by population, before | 0.0 | 9.4 | 25 | 32 | 28 |
| world by population, after | 0.0 | 0.5 | 11 | 12 | 27 |
| districts, before | 6.6 | 17 | 33 | 50 | 86 |
| districts, after | 0.0 | 1.1 | 17 | 46 | 86 |
| districts by population, before | 10 | 30 | 35 | 56 | 87 |
| districts by population, after | 0.0 | 1.5 | 14 | 48 | 87 |
| counties, before | 2.4 | | 36 | | |
| counties, after | 0.0 | | 7.7 | | |

Counties by population are left out: their areas are not reached before or after (see below).

## Figures

Each figure shows the input, the cells before and the cells after the change. Hatched land belongs to another region
when the start points are moved by 1 km. All results of `RasterBackend` change.

![US states](states-unweighted.png)

![US states by population](states-weighted.png)

![World countries](world-unweighted.png)

![World countries by population](world-weighted.png)

![Congressional districts](districts-unweighted.png)

![Congressional districts by population](districts-weighted.png)

![Counties](counties-unweighted.png)

## Run time and memory

30 iterations, 2 numba threads, one machine (shared with other work), compiled functions cached. Peak memory is that
of the whole process. World is projected to EPSG:8857.

| input | regions | time before / after (s) | peak memory before / after (MB) |
|---|---|---|---|
| states | 49 | 1.1 / 0.6 | 390 / 355 |
| states by population | 49 | 1.0 / 1.1 | 333 / 377 |
| world | 177 | 2.4 / 0.6 | 391 / 345 |
| world by population | 177 | 5.2 / 5.1 | 384 / 418 |
| districts | 432 | 7.8 / 1.9 | 463 / 371 |
| districts by population | 432 | 8.1 / 6.3 | 520 / 563 |
| counties | 3108 | 53 / 5.0 | 642 / 526 |
| counties by population | 3108 | 489 / 389 | 1826 / 1874 |
| elastic boundary, states | 49 | 2.4 / 1.8 | 443 / 368 |
| elastic boundary, states by population | 49 | 1.7 / 2.2 | 372 / 375 |
| elastic boundary, world by population | 177 | 3.6 / 3.7 | 382 / 384 |
| elastic boundary, districts by population | 432 | 4.3 / 4.5 | 402 / 483 |
| elastic boundary, counties | 3108 | 41 / 4.6 | 701 / 534 |
| geodesic, states | 49 | 1.8 / 1.8 | 451 / 435 |

Weighted runs use up to 80 MB more: the new kernel is compiled code that they did not load before. The first call
ever also compiles it, once (about 5 s).

## Area errors

Mean and maximum in percent. Without weights the cells are not solved to equal area.

| input | before | after |
|---|---|---|
| states | 5.6 / 26 | 3.7 / 16 |
| states by population | 0.002 / 0.07 | 0.001 / 0.01 |
| world | 36 / 295 | 37 / 296 |
| world by population | 0.000 / 0.01 | 0.000 / 0.01 |
| districts | 37 / 90 | 41 / 116 |
| districts by population | 0.01 / 0.20 | 0.01 / 0.22 |
| counties | 54 / 239 | 54 / 252 |
| counties by population | 15 / 3408 | 3.2 / 197 |

## What remains

- **The relaxation.** Areas and centroids are now exact, and the difference for a move of 1 km still grows with the
  number of iterations (districts / districts by population): 5 iterations 3.0 / 4.1 %, 10: 5.1 / 5.9 %,
  30: 17 / 14 %, 100: 38 / 48 %. Where two arrangements are both stable, a small difference is amplified until one of
  them is taken.
- **1 m is not exactly zero in every run.** At 10 iterations districts by population change 3.4 %, at 100
  iterations 1.0 %.
- **Some cases are worse** in the one random move above: states at 1 km and 100 km, states by population at 100 km.
  With an elastic boundary, plain steps raise the 1 km value for states (3.8 to 11 %) and lower most other elastic
  values.
- **Counties by population miss their areas.** The final area solve stops after 50 steps without converging, before
  and after this change, and its error depends on tiny differences of its start: 0.001 % to 25 % mean error for
  nearly identical states of the relaxation. It also takes most of the run time and memory of that case.
