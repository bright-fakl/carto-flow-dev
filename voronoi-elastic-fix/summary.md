---
title: Regular elastic boundary for the Voronoi cartogram, options and recommendation
description: The elastic step is scaled to full speed in every iteration; a step that follows the pressure and decays, with refined rings, removes the spikes. Decision needed before a pull request.
kind: study
status: led-to
topic: voronoi
project: carto-flow
date: 2026-12-25
issue: 438
branch: fix/voronoi-elastic-spikes (local, not pushed)
base: main
before: main @ fa0b5c7
after: fix/voronoi-elastic-spikes
inputs: bundled US states, countries of Africa and Europe, a 7 x 7 grid
related: voronoi-elastic-spikes, voronoi-elastic-share
closed: 2026-12-26 18:20
---

## Decision needed

Option D below is implemented on a local branch. No pull request is open, because it changes what
`ElasticBoundary.strength` and the number of iterations do:

- Before, the outline kept moving with every iteration. After, it settles at about 250 iterations.
- Before, a larger `strength` deformed more. After, strength above about 0.1 gives nearly the same outline:
  on the US states (unweighted, 200 iterations) the area that changes sides is 12 % of the map at 0.05,
  30 % at 0.3 and 32 % at 1.0.

The recommendation is D. Signature and default value are unchanged.

## Cause

1. The velocity is scaled to a maximum of 1 in every iteration, so the fastest vertex moves
   `strength` cell radii however small the density differences are. Pixel noise then drives the boundary at
   full speed. The 7 x 7 grid, which needs no deformation, turns into a sheared parallelogram.
2. The boundary rings get no new vertices, so stretched edges become long straight spikes.
3. Vertices outside the grid get an extrapolated velocity, which amplifies the spikes until the ring
   coordinates are unusable (`GEOSException`).

## Options

![Options on the US states, unweighted](options.png)

| Option | 200 iterations: outline length | Remark |
|---|---|---|
| A: refined rings, substeps, velocity clipped at the grid edge | 1.55 x | deep folds: the boundary still moves at full speed |
| B: A and a step that shrinks by 2 % per iteration | 1.58 x | deep folds: the first iterations are still at full speed |
| C: A and a step proportional to the pressure | 1.13 x | good at 200 iterations, 1.74 x at 1000: noise accumulates |
| D: A, proportional step and decay | 1.05 x | 1.05 x at 200 and at 500 iterations |

Outline length is relative to the input outline. A smaller default `strength` or `step_scale` only delays
the spikes, because the step still does not shrink. Also tried and rejected: moving the input density
with the boundary in unweighted runs, as weighted runs do (noisier, mean area spread 0.025 against 0.009).

## What D does

- The velocity solves `div v = rho / mean(rho) - 1`; the step is `strength * v`, at most `strength` cell
  radii, times `0.98**iteration`. The total deformation is bounded for any number of iterations.
- Rings keep vertices at most one grid cell apart.
- The flow is applied in substeps small enough to keep the map one-to-one.
- A point outside the grid takes the velocity at the grid edge (in the Voronoi flow only).

Tests check the one-to-one property on a field that folds the plane in one step, the velocity outside the
grid, and that the outline at 250 and 350 iterations is the same.

## Before and after

Red is the input outline. "Farthest" is the largest distance of the result's outline from the input outline
as a share of the map width; part of it is the intended deformation.

![Iterations](iterations.png)

![Weights, strength, bbox boundary and premorph](settings.png)

![Other data](data.png)

Other measurements with D:

- Resolution 150 and 600: outline length 0.95 x and 1.11 x.
- A relative change of 1e-15 of the input moves no generator by a visible amount at 250 iterations
  (before: 342 km).
- Run time on the US states is about the same as before at 200 iterations.

## What remains

- Narrow folds remain at deep inlets of the input, for example on the Mid-Atlantic coast of the US states
  and on the coast of Europe.
- Weighted runs show a fine roughness of the outline (particle noise in the carried density), visible on the
  west coast and on the bbox sides.
- Some moved rings still cross themselves at a scale below one grid cell in weighted runs; `make_valid`
  repairs them as before.
- The union of the US states has 773 parts without visible area (gaps between states), which the elastic
  boundary carries along.
- The displacement kernel used by the flow cartogram still extrapolates. Clipping it there made two flow
  tests fail, because points in the outer half cell of the grid rely on it.
- One assertion changed: Wyoming is no longer required to lie on the inward side in the data-following test.
  It has no border on the outline, and at strength 0.05 the boundary no longer reaches its neighborhood.
