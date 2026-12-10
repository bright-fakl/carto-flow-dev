---
title: "Voronoi: weight of zero"
description: create_voronoi_cartogram accepts a weight of zero; the region ends as a point at its generator and the other cells share the area.
kind: pr
pr: 243
url: https://github.com/bright-fakl/carto-flow/pull/243
topic: voronoi
project: carto-flow
branch: feat/voronoi-zero-weight
base: fix/partition-shrink-zero-core
date: 2026-12-10 00:30
before: the branch of PR 240
after: feat/voronoi-zero-weight
related: partition-zero-core-pr, zero-value-handling-study
inputs: US states (bundled), population with Texas or Wyoming set to 0; a 3 x 3 grid of squares with one region of value 0, as a square or a point polygon.
---

## Figures

figure: fig_texas.png — Texas with value 0. Before: ValueError. After: a point (x) for Texas, without and with premorph.

## Result

| US states, zero region | others, mean / max error % |
|---|---|
| Wyoming, raster | 0.002 / 0.10 |
| Wyoming, row removed by hand | 0.001 / 0.04 |
| Texas, raster | 0.042 / 0.63 |
| Texas, row removed by hand | 0.036 / 0.62 |
| Texas, premorph | 0.092 / 0.93 |

- The point is where the generator held its last pixels. It is not the centroid of the original region.
- The `geodesic` mode and `ExactBackend` ignore all weights, so a zero-value region gets a normal cell there.
- With `premorph`, Texas at 0 leaves 2 invalid polygons in the flow step, as the flow cartogram does for this input.

## Change

- Zero weights pass the weight check; at least one weight must be positive.
- Divisions by a zero target are avoided (area error, relative cell counts); no warning is suppressed.
- The final power diagram is fitted to the generators with a positive weight.
- Zero cells are not degenerate, have no adjacency pairs and are not swapped by topology repair.

## Verification

2288 passed, 2 skipped, 4 xfailed; the two removed-layout module tests fail locally only. mypy is clean.
