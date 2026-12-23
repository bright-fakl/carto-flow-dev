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
inputs: World population and GDP by country (EPSG:8857 and sphere), US states with Alaska and Hawaii, synthetic squares. Default MorphOptions; main including the area floor of PR 409.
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

## Sphere

`"prescale"` follows the same rules as in the plane; before, it only shrank groups. A growing group also stays short of
the antipode of its center. `"prescale-exact"` on the world population raises: 17 overlapping pairs.

| case | mode | status | iterations | mean error | max error | invalid | overlapping pairs | time |
|---|---|---|---|---|---|---|---|---|
| world population | before | converged | 280 | 0.7 % | 10 % | 0 | 0 | 0.7 s |
| world population | after | converged | 270 | 1.9 % | 9 % | 0 | 0 | 2.7 s |
| world GDP | before | stalled | 400 | 6.8 % | 251 % | 8 | 7 | 0.9 s |
| world GDP | after | completed | 500 | 7.4 % | 264 % | 5 | 6 | 2.8 s |
| population without Antarctica | before | converged | 390 | 1.3 % | 9 % | 0 | 0 | 0.8 s |
| population without Antarctica | after | converged | 377 | 1.7 % | 10 % | 0 | 0 | 2.5 s |
| GDP without Antarctica | before | completed | 500 | 13.9 % | 1322 % | 13 | 9 | 1.0 s |
| GDP without Antarctica | after | completed | 500 | 15.3 % | 1325 % | 10 | 9 | 1.6 s |
| small landmasses that grow | before / after | converged | 100 / 85 | 4.1 / 4.6 % | 5 / 6 % | 0 | 0 | |
| across longitude 180 | before / after | converged | 63 / 54 | 4.0 / 3.7 % | 5 / 5 % | 0 | 0 | |
| next to a pole | before / after | converged | 75 / 57 | 4.5 / 3.9 % | 6 / 5 % | 0 | 0 | |
| near the antipode | before / after | converged | 158 / 102 | 4.2 / 4.1 % | 6 / 6 % | 0 | 0 | |
| two small antipodal regions | before / after | converged | 106 / 1 | 3.8 / 0.0 % | 4 / 0 % | 0 | 0 | |

`"flow"`: world population stalled with 2.1 % mean and 353 % max error; world GDP completed with 10.2 % mean, 16 invalid
regions and 11 overlapping pairs; without Antarctica converged with 1.3 % (population).

With the default tolerances the morph stops as soon as they are met, and the converged world runs end at a higher mean
error than before. With tighter tolerances (`mean_tol=0.005, max_tol=0.02`):

| case | mean error before | mean error after |
|---|---|---|
| world population (stalled) | 0.49 % | 0.21 % |
| population without Antarctica | 0.29 % | 0.07 % |
| world GDP (stalled) | 5.8 % | 3.2 % |
| GDP without Antarctica (stalled) | 5.2 % | 5.9 % |

On the world maps 10 or 11 of the 12 to 14 growing landmasses are stopped by contact. The pre-scaling carries out
52 to 56 % of the change of landmass area, against 50 % for shrinking alone. Finding the fractions takes 1 to 2.5 s.

![world on the sphere with input outlines](sphere_world.png)

![synthetic cases on the sphere with input outlines](sphere_synthetic.png)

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
