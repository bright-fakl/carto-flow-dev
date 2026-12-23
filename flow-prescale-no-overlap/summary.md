---
title: "Pre-scaling stops before landmasses overlap"
description: component_scaling="prescale" stops a growing landmass at first contact, and "prescale-exact" raises on overlap. On the world map in EPSG:8857 the morph goes from stalled with 38 % mean error to 1.5 % without overlaps.
kind: pr
pr: 413
url: https://github.com/bright-fakl/carto-flow/pull/413
topic: flow
project: carto-flow
branch: feat/prescale-no-overlap
base: main
date: 2026-12-23
before: Every landmass is scaled to its target area; overlaps stay in the result, with a warning.
after: A shrinking landmass is scaled fully and a growing one stops at first contact; "prescale-exact" scales fully and raises on overlap.
inputs: World population by country without Antarctica (EPSG:8857 and sphere), US states with Alaska and Hawaii, synthetic squares. Default MorphOptions; main including the area floor of PR 409.
---

## Rule

Shrinking landmasses are scaled to their targets. Growing landmasses grow together, each by the same fraction of its
change of area; a pair that meets keeps the size it has then, and the others grow on. A collision is an added overlap of
over 0.0001 % of the smaller region. Without any overlap under full scaling, the factors are unchanged.

## World, EPSG:8857

| mode | status | iterations | mean error | median | max | invalid | overlapping pairs |
|---|---|---|---|---|---|---|---|
| no pre-scaling | stalled | 420 | 460 % | 0.3 % | 75880 % | 2 | 0 |
| prescale, before | stalled | 160 | 38 % | 1.3 % | 2555 % | 5 | 15 |
| prescale, after | completed | 500 | 1.5 % | 0.8 % | 10 % | 2 | 0 |
| flow | stalled | 430 | 1.4 % | 1.1 % | 11 % | 1 | 0 |

Errors are against targets of the whole map. Overlapping pairs: more than 1 % of the smaller region. Run times are
about 1 s, 0.5 s, 1.4 s and 7 s. Stopping the growth takes about 0.4 s of the pre-scaling.

![world results with input outlines](world.png)

![world after the pre-scaling only](world_prescaled.png)

## How much of the size change the morph achieves

24 landmasses, 12 of which grow; 11 are stopped by contact. The smallest fraction of the growth that the pre-scaling
carries out is 0.04: the mainland of Africa and Eurasia and Japan stop together there.

| case | landmasses stopped | change carried out by the pre-scaling | share of the rest done by the morph | total |
|---|---|---|---|---|
| world | 11 of 12 growing | 54 % | 89 % | 95 % |
| two squares | 2 of 2 | 54 % | 92 % | 96 % |
| chain of four squares | 4 of 4 | 65 % | 92 % | 97 % |
| island off a mainland | 2 of 2 | 54 % | 88 % | 95 % |

Shares are of the summed absolute change of area of the landmasses. Growth of area on the world map, target and result:
Japan 5.51 and 5.52 (1.19 after the pre-scaling), Taiwan 12.1 and 12.1 (2.63), Philippines 6.53 and 6.54 (1.81),
Ireland 4.11 and 4.12 (1.17).

## Synthetic cases

| case | mode | mean error | max error | overlapping pairs |
|---|---|---|---|---|
| two | before / after / flow | 0.0 / 4.6 / 4.0 % | 0 / 6 / 5 % | 1 / 0 / 0 |
| chain | before / after / flow | 0.0 / 4.2 / 4.4 % | 0 / 6 / 6 % | 4 / 0 / 0 |
| island | before / after / flow | 0.0 / 4.4 / 3.5 % | 0 / 8 / 8 % | 1 / 0 / 0 |

All runs converge. The full scaling reaches the areas exactly in one step, with the shapes on top of each other. After
the change the morph stops within its tolerance, and landmasses that were stopped by contact touch in the result.

![synthetic results with input outlines](synthetic.png)

![synthetic after the pre-scaling only](synthetic_prescaled.png)

## Unchanged cases

- US states with Alaska and Hawaii, and squares far apart: no overlap under full scaling, identical factors and results.
- Sphere: `"prescale"` only shrinks, as before. World on the sphere: converged after 390 iterations, mean error 1.3 %,
  no overlaps; `"flow"` converges after 363 iterations with 1.3 %. `"prescale-exact"` raises: 17 overlapping pairs.

## Collision threshold

With 1 % of the smaller region as the collision threshold, the world morph stalls (mean error 4.4 %, 4 overlapping
pairs), so the threshold of the stop is 0.0001 %. The error of `"prescale-exact"` keeps the 1 % threshold.

## Voronoi

`prescale_components` stops at contact too. Mean area error of the cells:

| case | no pre-scaling | full | stops at contact |
|---|---|---|---|
| world, no premorph | 0.003 % | 0.010 % | 0.003 % |
| world, premorph | 0.005 % | 0.004 % | 0.004 % |
| two squares, no premorph | 0.02 % | 0.21 % | 0.02 % |
| two squares, premorph | 0.29 % | 0.46 % | 0.21 % |
