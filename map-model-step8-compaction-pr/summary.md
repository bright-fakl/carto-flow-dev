---
title: "Map model, step 8: compaction passes results on"
description: compact_coverage takes a result in its computed coordinates, keeps its own map, and accepts crossing outlines
kind: pr
pr: 465
url: https://github.com/bright-fakl/carto-flow/pull/465
topic: infra
project: carto-flow
branch: feat/compaction-keeps-map
base: feat/results-pass-the-map
date: 2026-12-24
related: map-model-plan, map-model-step8-pass-map-pr, map-model-step8-crossed-pr
before: a result of the plane was converted to the input coordinates and back, and crossing outlines were rejected
after: the computed regions are taken, the compaction keeps its map, crossing outlines are repaired
inputs: flow results of US states in longitude and latitude and on grid 32; a compaction of the first
---

## The change

No call changes:

```python
flow = create_flow_cartogram(states, "Population")
compacted = compact_coverage(flow)
cells = create_voronoi_cartogram(compacted)  # in the coordinates of the compaction
```

![Input, before and after for three chains](chains.png)

## Measures

Difference in shape per region, share of its area.

| Chain | median | largest |
|---|---|---|
| lon/lat flow result, compacted | 0.9 % | 37 % (District of Columbia) |
| Voronoi cartogram of a compaction result | 5 % | 28 % |

- The converted table of the flow result held 45 more points (of 34,555) than the computed regions. Scaling the
  computed regions by 1 + 1e-12 changes the compaction by as much in the median (0.9 %), and by 6 % at most.
- The flow result with crossing outlines is compacted with area errors below 0.002 %.

## Crossing borders in the input

The repaired outlines cross their neighbors at a few places. The borders that cross were divided ever finer, up to
340,000 mesh points instead of 6,000, which used up the memory. This also happened with a plain table on the main
branch. Borders that already cross in the input are now left at the normal spacing.

## Left as it is

- A compaction result on the sphere that is passed on again can warn that some of its outlines are not valid polygons.
