---
title: "shrink: empty core for a zero fraction"
description: With a zero core fraction in a sequence, shrink and partition_geometries kept a core of 0.1 % of the area. The core is now empty.
kind: pr
pr: 240
url: https://github.com/bright-fakl/carto-flow/pull/240
topic: proportional
project: carto-flow
branch: fix/partition-shrink-zero-core
base: main
date: 2026-12-09 22:00
before: main at 6d710ab
after: fix/partition-shrink-zero-core
related: zero-value-handling-study
inputs: a 10 x 10 square with core fraction 0.
---

## Figures

figure: fig_core.png — Parts of the square before and after. Red: the core of fraction 0, which had area 0.100 and 0.040 before.

## Change

- `shrink` clamped the fraction to shrink to between 0.001 and 0.999. For a zero core this left 0.1 % of the remaining area. The shell outside the core now takes all of it, and the core is an empty polygon.
- `partition_geometries(method="shrink")` changes with it. `split` and a single fraction of zero already returned empty polygons.
- A core fraction that is small but not zero is still subject to the clamp (not changed here).

## Verification

2246 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only (leftover `__pycache__` folders).
