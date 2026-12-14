---
title: Faster component scaling field, in the plane and on the sphere
description: Step 16 of the component scaling plan. The same results up to rounding in 4 to 55 percent less time. Coarser outline sampling shown as an option to decide on.
kind: pr
pr: 298
url: https://github.com/bright-fakl/carto-flow/pull/298
topic: flow
project: carto-flow
branch: perf/component-field
base: main
date: 2026-12-15 06:00
before: main @ 19f04ae
after: perf/component-field
inputs: world countries and US states, population
---

## Change

Exact speedups of the `component_scaling="flow"` field. Results are the same up to rounding, so there is nothing to
compare by eye for the change itself.

| complete morph, `"flow"` | main | this PR | plain morph |
|---|---|---|---|
| world, 256, sphere | 17.4 s | 12.3 s | 3.1 s |
| world, 512, sphere | 16.8 s | 11.0 s | 2.5 s |
| US states, 256, sphere | 3.8 s | 3.2 s | 0.9 s |
| world, 256, plane | 11.0 s | 8.0 s | 0.6 s |
| world, 512, plane | 9.8 s | 8.0 s | 1.6 s |
| US states, 256, plane | 2.0 s | 0.9 s | 0.2 s |
| US states, 512, plane | 3.6 s | 1.7 s | 0.5 s |

One thread, the same iteration counts on both. The field alone, per computation:

| | main | this pull request |
|---|---|---|
| world, 512, sphere | 371 ms | 253 ms |
| world, 1024, sphere | 736 ms | 449 ms |
| US states, 512, sphere | 106 ms | 75 ms |
| world, 512, plane | 159 ms | 117 ms |
| US states, 512, plane | 139 ms | 46 ms |

The field is computed again after at most `recompute_every` (10) iterations.

## Not in this pull request: coarser outline sampling

The field samples outlines every sixth of the blend width. A third instead makes the world maps 25 to 40 % faster
again, but changes the result: the field moves by up to 11 to 22 % of its largest speed at single cells.

![sampling](sampling.png)

| world, 512 | iterations | max error | mean log error |
|---|---|---|---|
| sphere, width / 6 | 411 | 8.7 % | 0.018 |
| sphere, width / 3 | 410 | 9.6 % | 0.023 |
| plane, width / 6 | 552 | 7.8 % | 0.010 |
| plane, width / 3 | 550 | 7.6 % | 0.005 |
