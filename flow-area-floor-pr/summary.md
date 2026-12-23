---
title: "Flow cartogram: a region of tiny weight reaches its target"
description: The error floor of a region with a positive value is at most a quarter of its target, and component_scaling="flow" uses the true target.
kind: pr
pr: 409
url: https://github.com/bright-fakl/carto-flow/pull/409
topic: flow
project: carto-flow
branch: fix/flow-area-floor
base: main
date: 2026-12-23
before: main
after: fix/flow-area-floor
related: flow-tiny-weight-study
inputs: bundled world data (176 regions, population) on the sphere and in EPSG:8857; an 8 x 8 coverage of unit squares with a separate 3 x 3 square of weight 1e-4; component_scaling="flow", balanced preset (world), grid 256 (synthetic).
---

## Change

For a region with a positive value the floor of the error is `min(error_floor * mean(target areas), target / 4)`, in the errors, the stopping test and the unmorphed state. `component_scaling="flow"` uses the true target. A region with value 0 keeps the floor.

## Results

Area over target. Mean and maximum are the reported errors.

| Case | main | PR |
|---|---|---|
| Sphere: Antarctica, Falklands | 9.67, 12.82 | 1.08, 1.02 |
| Sphere: status, mean %, max %, invalid regions | converged at 420; 1.14, 9.99, 3 | converged at 288; 1.16, 9.85, 1 |
| EPSG:8857: Antarctica, Falklands | 10.69, 12.99 | 1.06, 1.00 |
| EPSG:8857: status, mean %, max %, invalid regions | converged at 436; 1.06, 9.95, 2 | converged at 445; 2.32, 9.59, 3 |
| Synthetic separate square | 9.29 | 1.10 |

The reported error of main measures the two small countries against the floor and not against their targets. In EPSG:8857 the PR run converges with a higher mean error and one more invalid region.

Data without a positive target below the floor gives bit-identical results to main: US states with and without a zero value with all three `component_scaling` settings, states on the sphere, congressional districts, counties, a multiresolution morph and the unmorphed state. These runs use one numba thread and fixed FFTW plans (`FFTW_ESTIMATE`); with the library's measured plans, two runs of main already differ at the rounding level.

## Figures

The input outline is the first column of every figure. In the region figures the output columns share a smaller scale than the input, and the dashed circle has the target area.

figure: regions_sphere.png — Sphere: Antarctica and the Falklands.

figure: world_sphere.png — Sphere: whole world, drawn in EPSG:8857.

figure: regions_flat.png — EPSG:8857: Antarctica and the Falklands.

figure: world_flat.png — EPSG:8857: whole world.

figure: synthetic.png — A separate square of weight 1e-4; the dotted outlines are the input.

## Limit

A target far below one grid cell that component scaling does not cover is still not reached. Such a run can now end `stalled` or `completed` with a large error instead of `converged`.
