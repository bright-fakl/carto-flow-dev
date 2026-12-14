---
title: Flat scaling field, fit and solver input of the component scaling
description: New module, not used by the library yet, so no result changes. Check that it is small enough to remove and that leaving the solver input as a choice is right for now.
kind: pr
pr: 286
url: https://github.com/bright-fakl/carto-flow/pull/286
related: flow-component-decisions, flow-combined-prescale-study
topic: flow
project: carto-flow
branch: feat/component-flow-module
base: main
date: 2026-12-14 09:00
before: main @ 8de9a15
after: feat/component-flow-module @ 401f917
inputs: US states, world, synthetic and degenerate shapes, against the prototype
---

## Change

Step 8 of the plan: `flow_cartogram/component_flow.py` with its tests (two files, about 430 lines). Each component
scales about its center and gets one shift from a least-squares fit between facing coasts; the velocities are blended on
the grid. The library does not use it yet, so no option and no result changes, and there are no figures.

## Verification

- Put into the morph loop, it reproduces the prototype: same iteration counts, vertex differences below 0.5 m on the US
  and world maps.
- 2884 passed, 2 skipped, 4 xfailed; mypy and pre-commit pass.

## For step 9

- The distance over which components affect each other is taken from the input area here; the prototype recomputed it
  every iteration (US largest error 7.06% against 7.08%).
- The solver input form is still a choice: see [the two decisions](../flow-component-decisions/).
