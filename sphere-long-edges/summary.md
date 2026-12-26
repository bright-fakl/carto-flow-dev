---
title: "Docs: long edges in longitude and latitude on the sphere"
description: The user docs say that long edges are shortest paths and how to keep them straight
kind: pr
pr: 487
url: https://github.com/bright-fakl/carto-flow/pull/487
topic: data
project: carto-flow
branch: docs/sphere-long-edges
base: main
date: 2026-12-25
before: the global data how-to does not say how long edges are read
after: a section describes it and recommends densify_coverage
inputs: two boxes that share an edge along the 49th parallel
---

## Change

Documentation only, one section in "Cartograms for Global Data". Results are unchanged.

## Figure

Input, then the flow cartogram on the sphere without and with `densify_coverage(gdf, 0.25)`. The dashed line is the
49th parallel. The plots draw straight lines between the exported points.

![Input, cartogram as drawn, cartogram after densify_coverage](long_edges.png)

## Checked on the border along the 49th parallel

| Method on the sphere | Northern edge at the middle, as drawn | After `densify_coverage` or `segmentize` |
|---|---|---|
| Flow cartogram | 49.85 | 49.00 |
| Noncontiguous cartogram | 49.79 | 49.00 |
| Partition | 49.79 | 49.00 |
| Dot density (northernmost dot) | 49.78 | 49.00 |
| Compaction | 49.72 | 49.00 |

Symbol layouts place their symbols differently for the two inputs, as the region areas differ.

## Why `densify_coverage`

`GeoSeries.segmentize(0.02)` on the US states in longitude and latitude gives 28 pairs of points that differ only by
rounding, and the coverage becomes invalid. `densify_coverage` at the same spacing gives none and the coverage stays
valid.
