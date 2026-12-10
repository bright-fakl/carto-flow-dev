---
title: "Flow cartogram: step floor lowered from dt/8 to dt*1e-5"
description: The adaptive step stopped shrinking at dt/8, where the area errors alternate around a plateau. With a floor of dt*1e-5 runs reach tight tolerances; runs that never reach dt/8 are identical.
kind: pr
pr: 239
url: https://github.com/bright-fakl/carto-flow/pull/239
topic: flow
project: carto-flow
branch: fix/flow-step-floor
base: main
date: 2026-12-09 20:00
before: main at baabe09
after: fix/flow-step-floor
related: flow-plateau-study
inputs: US states and congressional districts (bundled), population; MorphOptions defaults except where stated.
---

## Figures

figure: fig_traces.png — Maximum area error per iteration, before and after. Left: states with tolerances that dt/8 cannot meet. Middle: districts at grid 128. Right: districts multiresolution, the one case that takes more iterations.

figure: fig_maps.png — Signed area error of the final states cartogram at tolerances 1e-6 (same color scale).

## Change

- `stepsize.FLOOR` is 1e-5 instead of 0.125. The limit on the first steps of a restart uses the same constant.
- Runs that never reach dt/8 give identical results.

## Counties

Counties (3108) never shrink the step, so the floor has no effect on them. On the resolution ladder (`grid="auto"`, input densified to 1 km, area_scale 1e-6):

| run | iterations | median % | mean % | max % | counties above 10 % |
|---|---|---|---|---|---|
| defaults, n_iter 1000 | stalled | 0.068 | 0.88 | 556 | 44 |
| defaults, n_iter 4000 | stalled | 0.079 | 0.77 | 527 | 29 |
| `validity="repair-crossings"`, n_iter 3000 | converged | 0.18 | 0.32 | 10 | 0 |
| `validity="repair-quadtree"`, n_iter 3000 | completed | 0.040 | 0.17 | 39 | 6 |

The large maximum errors of plain runs go away with the crossing repair: the runs differ only in the repair and the budget, and the budget alone does not remove them. A ladder that starts at 128 tangles the counties (see [exploration-county-hierarchical-prototype](../exploration-county-hierarchical-prototype/index.html)).

## Verification

- Full suite: 2244 passed, 2 skipped, 4 xfailed.
- 41 cases of the adaptive step set and 28 further cases (quadtree windows, density modulators, prescale_components, grid 1024, counties): see [flow-plateau-study](../flow-plateau-study/index.html), sections 9 and 10.
