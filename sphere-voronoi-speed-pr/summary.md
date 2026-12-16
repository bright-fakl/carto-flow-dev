---
title: "Voronoi on the sphere: run time (#262)"
description: Compiled loops and a smaller land intersection; 3 to 7 times faster with the same cells.
kind: pr
pr: 307
url: https://github.com/bright-fakl/carto-flow/pull/307
topic: voronoi
project: carto-flow
branch: perf/voronoi-sphere-cells
base: fix/voronoi-solve
date: 2026-12-15 23:30
before: fix/voronoi-solve @ 7f26039
after: perf/voronoi-sphere-cells
inputs: the world and the most populous countries, weighted by population
---

## Changes

- Sample ownership, cell clipping, cell outlines and the area derivatives run in numba.
- A cell is intersected only with the parts of the land it can meet.

| input, 4 numba threads | before | after |
|---|---|---|
| world, `boundary="union"` | 61 s | 18 s |
| world, `boundary="bbox"` | 74 s | 11 s |
| 40 most populous countries, union | 4.7 s | 1.7 s |
| 10 most populous countries, union | 1.2 s | 0.6 s |

On these four inputs no cell's area error changes by more than 0.00003 percentage points.

## Figures

![cells](cells.png)

The world with `boundary="bbox"` before and after: the same cells. The times are of a separate run.
