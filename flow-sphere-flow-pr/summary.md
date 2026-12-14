---
title: component_scaling="flow" on the sphere
description: Step 15 of the component scaling plan. Landmasses grow and shrink as whole shapes also with projection="sphere".
kind: pr
pr: 297
url: https://github.com/bright-fakl/carto-flow/pull/297
topic: flow
project: carto-flow
branch: feat/flow-on-sphere
base: main
date: 2026-12-15 04:00
before: main @ e8fd0f0
after: feat/flow-on-sphere
inputs: world countries, population
---

## Change

`component_scaling="flow"` works with `projection="sphere"`.

## World countries

Input, plain sphere morph and `"flow"`, at 256 and 512 cells; whole map and Europe, Africa and Asia.

![world](world.png)

- Australia and the islands of Southeast Asia keep their shapes with `"flow"`; the plain morph draws them out into thin
  arcs.
- Canada and Russia are thin in both.
- Antarctica, without population, shrinks to almost nothing with `"flow"`; the plain morph leaves it as a line along the
  lower edge.

| | iterations | max error | mean log error | invalid polygons |
|---|---|---|---|---|
| 256 cells, plain | 1902 | 9.8 % | 0.004 | 0 |
| 256 cells, `"flow"` | 536 | 10.0 % | 0.002 | 0 |
| 512 cells, plain | 1111 | 10.0 % | 0.014 | 0 |
| 512 cells, `"flow"` | 411 | 8.7 % | 0.018 | 0 |

The numbers differ from those of [step 14](../flow-sphere-field-pr/), where the script added vertices to the input
first.

## Other options, world at 256 cells

| options | result | max error |
|---|---|---|
| landmarks and displacement coordinates | converged in 536, 177 of 177 landmarks in their countries | 10.0 % |
| `component_strength=0.5` | converged in 253 | 7.8 % |
| `recompute_every=5` | converged in 250 | 9.6 % |
| `adaptive_dt=False` | converged in 536 | 10.0 % |
| `area_scale=1e-6` | converged in 536 | 10.0 % |
| blend width 500 km, reach 3000 km | stalled after 460 | 12.4 % |
