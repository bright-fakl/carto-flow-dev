---
title: "One rule for regions without area"
description: A region of value zero ends as a point where the method allows it, a point polygon is valid input with value zero, and empty geometries raise. Covers flow, noncontiguous, split, shrink, partition, dot density and the symbol layouts.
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
inputs: a 10 x 10 square with core fraction 0; a 3 x 3 grid of squares with one region as a regular, point or empty geometry, with a zero or nonzero value.
---

## Figures

figure: fig_core.png — The core of fraction 0 in `shrink`: 0.1 % of the area before, no area after.

## Rule

- A region of value zero ends as small as the method makes it, a point where possible.
- A point polygon is valid input with value zero. With another value, position-based methods use its position and area-based methods raise.
- An empty geometry raises.

## Behavior

| function | regular, 0 | regular, ≠0 | point, 0 | point, ≠0 | empty |
|---|---|---|---|---|---|
| flow | speck (about 0.1 % of a mean region) | ok | point, moved by the flow | `ValueError` (as before) | `ValueError` (as before) |
| noncontiguous | **point** (was empty) | ok | **point** (was an error) | `ValueError` | `ValueError` (as before) |
| `split`, `shrink`, `partition_geometries` | **point** (was empty; 0.1 % for a zero core of `shrink`) | ok | **point** | **`ValueError`** in `partition_geometries` (was a warning) | **`ValueError`** (was empty parts) |
| `generate_dot_density` | no dots | ok | no dots | **`ValueError`** (value was dropped silently) | **`ValueError`** (value was dropped silently) |
| symbol layouts | point | ok | point | symbol at that position | **`ValueError`** (was a GEOS error) |

## Flow keeps its speck

Collapsing the flow's remaining speck to a point after the run was tried and dropped. It moved neighbor vertices, it was only safe for some interior specks (a speck on the coast leaves a notch; in Kansas the collapse would make two neighbors self-intersect), and so the result was a point in some cases and a speck in others. The speck is what the algorithm produces. If a run ends before the speck is small, it can dominate the reported maximum error.

## Not covered

Voronoi and `compact_coverage`. `tiles` with `tile_count=0` has no row for the region; this is intended (decided 2026-12-09).

## Verification

2280 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only (leftover `__pycache__` folders). New tests: `tests/test_zero_value_rule.py`.
