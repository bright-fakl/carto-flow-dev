---
title: "Map model, step 8: results give their map"
description: Symbol cartograms and the Voronoi pre-morph take the map of a result on the sphere instead of reading its polygons
kind: pr
pr: 461
url: https://github.com/bright-fakl/carto-flow/pull/461
topic: voronoi, symbol
project: carto-flow
branch: feat/results-pass-the-map
base: feat/voronoi-crossed-results
date: 2026-12-24
related: map-model-plan, map-model-step8-crossed-pr, map-model-step8-read-once-pr
before: polygons with a point every 25 km are made from a result and read into a map again
after: the points and borders of the result are passed on
inputs: flow results of US states and world countries on the sphere (grid 128); compacted US states on the sphere
---

## The change

No call changes:

```python
flow = create_flow_cartogram(world, "pop_est", projection="sphere")
symbols = create_symbol_cartogram(flow, "pop_est")
cells = create_voronoi_cartogram(flow, weights="pop_est", premorph=True)  # continues the flow cartogram
```

A compaction result on the sphere is now continued on the sphere with `projection="auto"`, as a flow result is.

## Symbols

Input, the result passed on, before and after.

![Symbol layouts](symbols.png)

## Voronoi with a pre-morph

![Voronoi with premorph](voronoi.png)

## Compaction result passed on

![Compacted states passed on](compacted.png)

## Measures

Difference in shape per row, median share of the area.

| Case | US states | world | Note |
|---|---|---|---|
| Voronoi | 0 | 0 | |
| tiles | 0 | 10⁻¹⁵ (83 of 177 change tile) | 51 change tile with the input scaled by 1 - 1e-11 |
| centroid | 10⁻⁶ | 10⁻⁴ (only Antarctica moves) | |
| packing | 0.1 % | 17 % | 17 % with the input scaled by 1 - 1e-11 |
| Voronoi with pre-morph | 12 % | 57 % | the flow starts from fewer points |

| Pre-morph, mean / largest error | before | after |
|---|---|---|
| US states | 1.7 % / 7.5 % | 1.3 % / 8.8 % |
| world | 7.1 % / 11508 % | 6.5 % / 10132 % |

Cell area errors stay within the tolerance in both. The largest pre-morph error of the world is that of a region
shrunk to almost nothing.

## What still works from polygons

- Voronoi cells are sampled on the union of the region polygons, which are a view of the map; nothing is read back.
- The pre-morph of the tile layout runs on merged and split pieces of regions, not on the regions of the result.
- A Voronoi result has cells and no map. A result of the plane has polygons with exactly the points of its map.
  Plane compaction results follow with the compaction part of step 8.
