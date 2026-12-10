---
title: "Compaction: landmarks, result object, zero target"
description: compact_coverage returns a result object, moves landmarks that stay inside their regions, and accepts a target value of zero and point polygons.
kind: pr
pr: 244
url: https://github.com/bright-fakl/carto-flow/pull/244
topic: flow
project: carto-flow
branch: feat/compaction-zero-target
base: feat/voronoi-zero-weight
date: 2026-12-10 12:00
before: the branch of PR 243
after: feat/compaction-zero-target
related: voronoi-zero-weight-pr, partition-zero-core-pr, zero-value-handling-study
inputs: US states (bundled). One state with target value 0 (Wyoming, Texas); five point rows; a regular grid of landmarks and 3000 random landmarks; southern Africa from the bundled world data (Lesotho is an enclave).
---

## Figures

figure: fig_landmarks.png — A grid of landmarks before and after compaction (new argument), including an enclave map.
figure: fig_compaction.png — Wyoming and Texas with value 0 (before: ValueError), and five point rows (before: ValueError).

## Result

| State with value 0 | remainder, share of mean state | others, max area miss |
|---|---|---|
| Wyoming | 0.3 % | 0.0004 % |
| Texas | 80 % | 83 % (one state, reported by the area warning) |

- The remainder consists of thin strands along former borders; it is not a point.
- Texas fails. California and Montana at zero shrank to about 5 % with no miss. Shrinking Texas in steps worked but is not implemented, since compaction is meant for small area changes.

| 3000 random landmarks | outside their region | parts mapped through a disk / by nearest vertex | run time without / with |
|---|---|---|---|
| US states, default | 0 | 50 / 0 | 6 / 15 s |
| US states, strength 0.8, coast_weight 0 | 0 | 50 / 0 | 9 / 16 s |
| US states, strength 1, split | 0 | 49 / 1 | 14 / 25 s |
| US states sized by population | 0 | 12 / 38 | 143 / 138 s |
| Africa, default | 0 | 51 / 0 | 12 / 12 s |

- A first version moved a point by the average movement of the surrounding outline. It left 15 of 1508 grid points outside at default settings, 942 when sizing by population, and 47 of 200 island points.
- Positions are approximate. At strength 0.8 points crowd where a shape changes a lot (Texas panhandle, southern Africa).
- Sized by population the map itself breaks down; landmark positions there are not meaningful beyond the region.

## Change

- A zero target becomes a millionth of the mean target; the region's islands are dropped. Zero rows are left out of the factor and miss warnings.
- `compact_coverage` returns `CompactedCoverage` instead of a GeoDataFrame.
- `landmarks=` takes points. Landmarks and point rows go through disk maps of each region part (mean value weights, convex boundary); holes are cut to the outer border. A point still outside its region is placed just inside.
- Step components in the solver are bounded before their length is taken (overflow in the Texas case).

## Verification

2309 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only. mypy, pre-commit and deptry are clean.
