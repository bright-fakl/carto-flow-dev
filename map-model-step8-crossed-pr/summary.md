---
title: "Map model, step 8: Voronoi from a result with crossing outlines"
description: A flow result whose outlines cross can be passed to the Voronoi cartogram
kind: pr
pr: 457
url: https://github.com/bright-fakl/carto-flow/pull/457
topic: voronoi
project: carto-flow
branch: feat/voronoi-crossed-results
base: refactor/map-model-leftovers
date: 2026-12-24
related: map-model-plan, map-model-step8-removals-pr
before: the Voronoi cartogram raises for a flow result with crossing outlines
after: cells are made, with a warning that names the row
inputs: US states (sphere grid 64, plane grid 32), world countries (sphere grid 128)
---

## The change

```python
flow = create_flow_cartogram(states, "Population", projection="sphere")
cells = create_voronoi_cartogram(flow)     # raised ValueError when an outline crossed
```

A region of a result whose outline crosses itself is taken as the area inside the outline, with a warning. A table
passed directly is checked as before. On the sphere the regions of a result are no longer read into the plane again for
the input check, which also failed for a region shrunk to a sliver: the world by population with default options. Symbol and tile layouts accepted these results already.

![Input, flow result and Voronoi cells](before_after.png)

| Input | Crossing outlines | Cells: mean / largest area error |
|---|---|---|
| US states, sphere, grid 64 | 1 | 0.02 % / 0.08 % |
| US states, plane, grid 32 | 4 | 1.5 % / 7.5 % (not within the tolerance) |
| world, sphere, grid 128 | 1 | 0.004 % / 0.06 % |

## Not covered

Compaction still raises for such a result; it follows after the compaction fix in pull request 454. A repaired region
and its neighbor no longer share the points at the crossing.
