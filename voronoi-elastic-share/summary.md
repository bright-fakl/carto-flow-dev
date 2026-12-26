---
title: "ElasticBoundary.strength is the share of area mismatch removed"
description: The elastic boundary is driven by the input regions and stops at a set share of their area mismatch; spikes gone, default strength 1.0 to confirm
kind: pr
pr: 479
url: https://github.com/bright-fakl/carto-flow/pull/479
branch: feat/voronoi-elastic-share
base: main
issue: 438
topic: voronoi
project: carto-flow
date: 2026-12-25
related: voronoi-elastic-strength, voronoi-elastic-fix, voronoi-elastic-spikes
before: main @ 34d7cbc
after: feat/voronoi-elastic-share
inputs: bundled US states, countries of Africa and Europe; unweighted and by population; default options
---

[PR 479](https://github.com/bright-fakl/carto-flow/pull/479) builds option B of the
[study](../voronoi-elastic-strength/index.html) and closes
[issue 438](https://github.com/bright-fakl/carto-flow/issues/438).

## To decide

**The default `strength` is 1.0 in this PR (before 0.3).** With the new meaning, 0.3 removes a quarter of the area
mismatch and changes about a third as much area as the old default; 1.0 removes 85 % and changes about as much area as
the old default. Keeping 0.3 would make the default elastic boundary much closer to a rigid one.

| Area that changes sides, % of the map | main 0.3 | new 0.3 | new 1.0 |
|---|---|---|---|
| US states, unweighted | 28 | 12 | 33 |
| US states, population | 33 | 12 | 31 |
| Europe, unweighted | 45 | 16 | 39 |
| Europe, population | 48 | 18 | 47 |
| Africa, unweighted | 14 | 5 | 16 |
| Africa, population | 15 | 4 | 13 |

The red line is the input outline.

![Old default, new 0.3 and new 1.0](default_choice.png)

## Cause

The elastic step was scaled to a maximum of one in every iteration, so the fastest vertex moved `strength` cell radii
however small the density differences were. The outline kept moving at full speed, its stretched edges became long
spikes, and long runs raised `GEOSException`.

## Fix

- The boundary is driven by the density of the input regions carried along by the flow: weight per region area, with
  weight 1 per region without weights. Without weights it therefore deforms toward regions of equal area, which is the
  target of the cells. Before, the areas of the Voronoi cells drove it, and Lloyd relaxation equalizes those without
  any boundary movement.
- The mismatch is the share of the map area that belongs to the wrong region, measured on the carried outlines of the
  input regions. The boundary stops once `0.85 * strength` of it is removed (the last step is shortened to end there),
  or when it stops falling for 20 iterations.
- One iteration moves a point by 0.1 times the velocity, at most 0.1 cell radii. Each point is limited on its own, so
  one tiny dense region does not slow the rest of the boundary.
- Rings keep vertices at most one grid cell apart, and the flow is applied in substeps that keep it one-to-one.

"Step fix" below is the other candidate, on a local branch: the velocity-proportional step with a 2 % decay.

## Before and after

Left: input outline. Middle: main at its default. Right: this PR at its default. `n_iter` 30.

![Before and after at the defaults](defaults.png)

Zoomed:

![Zoom](zoom.png)

Values of `strength`:

![Strength](strength.png)

## Run time

Seconds, two threads, one machine, `n_iter` 30 (the default), resolution 300, median of three runs.

At the default strength of each:

| Data | main 0.3 (old default) | new 1.0 (new default) |
|---|---|---|
| US states, unweighted | 2.0 | 2.0 |
| US states, population | 2.7 | 1.5 |
| Europe, unweighted | 1.0 | 1.2 |
| Europe, population | 0.5 | 0.6 |
| Africa, unweighted | 1.3 | 1.3 |
| Africa, population | 0.4 | 0.4 |

At equal strength the new code is not slower than main beyond 0.2 s in any case. At the new default it is 0.2 s slower
on Europe unweighted and 0.1 s on Europe by population, where 1.0 deforms in all 30 iterations; the target "not slower
than main at the defaults" is missed by that much.

All strengths:

| Data | Strength | main | step fix | new |
|---|---|---|---|---|
| US states, unweighted | 0.1 | 1.9 | 2.8 | 1.1 |
| US states, unweighted | 0.3 | 2.0 | 2.8 | 1.1 |
| US states, unweighted | 0.5 | 2.0 | 2.9 | 1.2 |
| US states, unweighted | 1.0 | 2.8 | 2.5 | 2.0 |
| US states, population | 0.1 | 2.0 | 2.7 | 0.9 |
| US states, population | 0.3 | 2.7 | 3.4 | 1.1 |
| US states, population | 0.5 | 4.8 | 4.8 | 1.0 |
| US states, population | 1.0 | 14.4 | 9.3 | 1.5 |
| Europe, unweighted | 0.1 | 1.1 | 1.2 | 0.9 |
| Europe, unweighted | 0.3 | 1.0 | 1.2 | 0.9 |
| Europe, unweighted | 0.5 | 1.1 | 1.1 | 0.9 |
| Europe, unweighted | 1.0 | 1.1 | 1.2 | 1.2 |
| Europe, population | 0.1 | 0.5 | 0.6 | 0.3 |
| Europe, population | 0.3 | 0.5 | 0.9 | 0.4 |
| Europe, population | 0.5 | 0.5 | 1.1 | 0.3 |
| Europe, population | 1.0 | 0.7 | 7.4 | 0.6 |
| Africa, unweighted | 0.1 | 1.2 | 1.2 | 0.9 |
| Africa, unweighted | 0.3 | 1.3 | 1.2 | 0.9 |
| Africa, unweighted | 0.5 | 1.3 | 1.3 | 0.9 |
| Africa, unweighted | 1.0 | 1.1 | 1.2 | 1.3 |
| Africa, population | 0.1 | 0.4 | 0.5 | 0.2 |
| Africa, population | 0.3 | 0.4 | 0.6 | 0.3 |
| Africa, population | 0.5 | 0.5 | 0.6 | 0.3 |
| Africa, population | 1.0 | 0.6 | 0.7 | 0.4 |

200 iterations, one run, seconds and outline length relative to the input; runs over 240 s were stopped:

| Data | Strength | main | step fix | new |
|---|---|---|---|---|
| US states, unweighted | 0.3 | 19.8 (3.79 x) | 13.8 (1.05 x) | 1.7 (0.90 x) |
| US states, unweighted | 1.0 | 29.8 (3.73 x) | 14.1 (1.00 x) | 2.6 (1.02 x) |
| US states, population | 0.3 | 38.6 (1.66 x) | 45.3 (1.09 x) | 1.7 (0.90 x) |
| US states, population | 1.0 | over 240 | over 240 | 2.2 (1.00 x) |
| Europe, unweighted | 0.3 | 3.7 (1.19 x) | 4.0 (1.05 x) | 1.3 (1.00 x) |
| Europe, unweighted | 1.0 | 9.9 (4.59 x) | 4.0 (1.07 x) | 1.5 (1.01 x) |
| Europe, population | 0.3 | 3.0 (1.02 x) | 11.4 (1.11 x) | 0.6 (1.00 x) |
| Europe, population | 1.0 | 9.2 (2.45 x) | over 240 | 1.0 (1.03 x) |
| Africa, unweighted | 0.3 | 3.9 (2.08 x) | 3.7 (1.02 x) | 1.4 (1.03 x) |
| Africa, unweighted | 1.0 | 4.2 (3.06 x) | 3.8 (1.05 x) | 1.5 (1.12 x) |
| Africa, population | 0.3 | 2.5 (1.20 x) | 3.3 (1.05 x) | 0.5 (0.99 x) |
| Africa, population | 1.0 | 6.4 (4.29 x) | 8.5 (1.23 x) | 0.7 (1.00 x) |

What made it fast, measured against the first implementation of option B:

- The speed limit per point instead of one scale for the whole field, and a step of 0.1 instead of 0.05. Before, the
  runs did not reach 85 % within 30 iterations. Against a reference with one scale for the field, step 0.05 and 200
  iterations, the outline at 30 iterations differs by 0.2 to 3.1 % of the map area (strength 1.0); eastern Europe by
  population differs most.
- The overlap test of the boundary parts prepares the larger part. On the US states, with several hundred tiny
  parts, this took about a quarter of the run.
- Refining all rings in one array operation.
- After the boundary has stopped, the iterations only relax the generators.

## Too few iterations

Removed share of the mismatch at `strength` 1.0 (full: 85 %) after `n_iter` iterations:

| Data | 5 | 10 | 20 | 30 |
|---|---|---|---|---|
| US states, unweighted | 38 % | 61 % | 81 % | 85 % |
| US states, population | 37 % | 61 % | 84 % | 85 % |
| Europe, unweighted | 38 % | 61 % | 83 % | 85 % |
| Europe, population | 35 % | 59 % | 80 % | 85 % |
| Africa, unweighted | 37 % | 60 % | 81 % | 85 % |
| Africa, population | 38 % | 62 % | 84 % | 85 % |

The run ends with less deformation than asked and gives no warning. A `tol` or `area_cv_tol` that ends the run early has
the same effect. Unweighted runs that stop early can also have less even cells.

![Few iterations](few_iterations.png)

## What changes for users

- The same `strength` below 1 deforms much less than before. Documentation examples that passed 0.02 or 0.05 now use
  the default.
- Without weights, results deform toward regions of equal area.
- More iterations than the boundary needs no longer change the outline.

## Limits

- The outline has rounded bumps where it moves far (eastern Europe by population, western Africa unweighted, the
  northeast of the US). The reference run with the fine step shows them too: they come from the particle histogram of
  the carried density. They are slightly stronger in eastern Europe with the faster settings.
- A narrow fold remains at the horn of Africa (unweighted) and at deep inlets of the US coast.
- On a coarse grid the mismatch stops falling before 85 %: on the US states unweighted at about 70 % at resolution 96
  and 78 % at 128. At 300 and 600 it is reached.
- `bbox` and `circle` outlines were run without errors but not compared in figures; premorph with an elastic boundary
  was not compared.
- Cell area errors after 30 unweighted iterations are larger than with the step fix in some cases, because the step fix
  follows the cells: US states at strength 1.0, mean area error 8.2 % against 1.2 % (main: 22.7 %). At 200 iterations it
  is 1.6 %.
