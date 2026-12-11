---
title: "Docs: county example errors and non-nested link cuts"
description: The county flow cartogram example names the causes of its large errors; the compaction limits say that cut links are not nested.
kind: pr
pr: 263
url: https://github.com/bright-fakl/carto-flow/pull/263
issue: 234
topic: flow
project: carto-flow
branch: docs/county-example-and-compaction-limits
base: main
date: 2026-12-11 02:32
---

## Measurements

The county example on current main, 3,108 counties:

| settings | status | counties more than 10 % off | mean error | invalid polygons | run time |
|---|---|---|---|---|---|
| as in the example | completed, 350 iterations | 44 | 0.9 % | 64 | 31 s |
| `validity="repair-crossings"`, `n_iter=3000` | converged, 1842 iterations | 0 | 0.3 % | 1 | 145 s |

Of the 44 counties with the example's settings, 34 have a target area below a tenth of their original area and 14 are invalid polygons.

The example keeps its settings, so its figures do not change.
