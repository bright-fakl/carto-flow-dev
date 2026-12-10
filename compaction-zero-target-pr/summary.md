---
title: "Compaction: zero target and point rows"
description: compact_coverage accepts a target value of zero and point polygons; a zero region shrinks as far as its borders allow, a point moves with the outline around it.
kind: pr
pr: 244
url: https://github.com/bright-fakl/carto-flow/pull/244
topic: compaction
project: carto-flow
branch: feat/compaction-zero-target
base: feat/voronoi-zero-weight
date: 2026-12-10 12:00
before: the branch of PR 243
after: feat/compaction-zero-target
related: voronoi-zero-weight-pr, partition-zero-core-pr, zero-value-handling-study
inputs: US states (bundled). One state with target value 0 (Wyoming, Texas); five point rows; 2000 random points inside the states.
---

## Figures

figure: fig_compaction.png — Wyoming and Texas with value 0 (before: ValueError), and five point rows (before: ValueError).

## Result

| State with value 0 | remainder, share of mean state | others, max area miss |
|---|---|---|
| Wyoming | 0.3 % | 0.0004 % |
| Texas | 80 % | 83 % (one state, reported by the area warning) |

- The remainder consists of thin strands along former borders; it is not a point.
- Texas fails. California and Montana at zero shrank to about 5 % with no miss. Shrinking Texas in steps worked but is not implemented, since compaction is meant for small area changes.

| 2000 random points | outside their region | largest distance, relative to mean region size |
|---|---|---|
| default settings | 10 | 0.016 |
| strength 0.8, coast_weight 0 | 31 | 0.021 |

## Change

- A zero target becomes a millionth of the mean target; the region's islands are dropped. Zero rows are left out of the factor and miss warnings.
- Point rows are not meshed; they move by the mean value coordinate average of the surrounding outline's movement.
- Step components in the solver are bounded before their length is taken (overflow in the Texas case).

## Verification

2296 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only. mypy, pre-commit and deptry are clean.
