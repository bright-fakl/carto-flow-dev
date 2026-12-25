---
title: "Map model, step 8: Voronoi cartograms keep a map"
description: A Voronoi cartogram on the sphere passes the points and borders of its cells on
kind: pr
pr: 466
url: https://github.com/bright-fakl/carto-flow/pull/466
topic: voronoi
project: carto-flow
branch: feat/voronoi-keeps-map
base: feat/compaction-keeps-map
date: 2026-12-25
related: map-model-plan, map-model-step8-compaction-pr, map-model-step8-pass-map-pr
before: a following step read the cell polygons, with a point every 0.1 degrees along the cell borders
after: a following step takes the points and borders of the cells
inputs: US states and world countries by population, projection="sphere", default options
---

## The change

No call changes. In the plane nothing changes.

```python
cells = create_voronoi_cartogram(states, "Population", projection="sphere")
compacted = compact_coverage(cells)
```

## US states

![Input, before and after for each following step](us.png)

## World

![Input, before and after for each following step](world.png)

## Measures

Difference between before and after, share of a region's area.

| Following step | US median / largest | World median / largest |
|---|---|---|
| Compaction | 3 % / 11 % | 0.5 % / 54 % |
| Voronoi | stopped before | 33 % / far above 100 % |
| Voronoi with pre-morph | 0.8 % / 6 % | not run |
| Symbols | 0.002 % / 0.02 % | 3 % / 155 % |
| Tiles | none | none in the median, over 100 % for single tiles |

| Case | Before | After |
|---|---|---|
| Compaction, US | warns that 39 rows do not match, 37 s | no warning, 51 s |
| Compaction, world | warns that 140 rows do not match, largest area error 1.5 % | no warning, 1.0 % |
| Second Voronoi, US | `GEOSException` | mean area error 0.01 % |
| Second Voronoi, world | mean area error 0.002 % | 2410 %, not converged |

## World: a second Voronoi cartogram

The result is worse for the world. One region with a weight of 2e-8 receives a whole island, and the run warns that
it did not converge.

The cause is not specific to the map. On the base branch, passing the same cells as a table with points every 0.5
degrees gives the same 2410 %. The start positions of the generators depend on the vertices of the regions, and the
area solve is sensitive to them. With 200 iterations the mean error is 0.03 %. This is not changed here.

## Left out

- A result of the plane keeps no map: no following step would use it.
- With an explicit `projection="sphere"` in the following call, the table of the result is read, as for every
  result. A second Voronoi cartogram of US states then still stops with a `GEOSException`: the union of the cell
  polygons has hundreds of holes of rounding size.
