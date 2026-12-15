---
title: Compiled distance transform and fit sums for the component scaling
description: Follow-up to the speed step. World maps about twice as fast, and the field closer to a densely sampled reference.
kind: pr
pr: 299
url: https://github.com/bright-fakl/carto-flow/pull/299
topic: flow
project: carto-flow
branch: perf/component-distance
base: main
date: 2026-12-15 09:00
before: main @ 46cc622
after: perf/component-distance @ 57e8746
inputs: world countries and US states, population
---

## Change

The blend measures distances to the real edges of each coast with a distance transform over the grid, in compiled code,
instead of searching among points sampled along the outlines. The fit's sums are compiled, and it compares coasts at
points every half blend width instead of every sixth.

## Maps

![maps](maps.png)

## Time

| complete morph, `"flow"`, 2000 iterations at most | main | this PR | plain morph |
|---|---|---|---|
| world, 256, sphere | 12.3 s | 5.1 s | 3.3 s |
| world, 512, sphere | 11.0 s | 7.7 s | 2.4 s |
| US states, 256, sphere | 3.2 s | 3.3 s | 0.9 s |
| world, 512, plane | 8.0 s | 4.0 s | 1.6 s |
| US states, 256, plane | 0.9 s | 0.8 s | 0.3 s |
| US states, 512, plane | 1.7 s | 1.4 s | 0.5 s |

## Field

| field, one computation | main | this PR | largest error, main | largest error, this PR |
|---|---|---|---|---|
| world, 512, sphere | 253 ms | 166 ms | 7.9 % | 1.5 % |
| world, 1024, sphere | 449 ms | 396 ms | 8.7 % | 1.1 % |
| US states, 512, sphere | 75 ms | 70 ms | 13.1 % | 4.6 % |
| world, 512, plane | 117 ms | 56 ms | 8.8 % | 1.0 % |
| world, 1024, plane | 164 ms | 75 ms | 8.3 % | 1.7 % |
| US states, 512, plane | 46 ms | 27 ms | 8.0 % | 8.1 % |

Errors are relative to the largest speed, against the field of `main` sampled ten times more densely.

## Coarse grids

The same grids converge or stall as on `main` (17 settings). US states on the sphere at 128 cells stalls on both: 16 %
max error on `main`, 219 % here, all from the District of Columbia, which is far smaller than a cell. `main` shows
617 % at 96 cells.
