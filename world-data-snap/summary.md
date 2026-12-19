---
title: Neighbors in the bundled world data share their borders
description: A half-millimeter gap between three countries broke projections of the dissolved Africa
kind: pr
pr: 352
url: https://github.com/bright-fakl/carto-flow/pull/352
topic: data
project: carto-flow
branch: fix/world-data-near-coincident
base: main
date: 2026-12-19
before: vertices up to some millimeters off a neighbor's border; a hole almost without width after dissolving
after: neighbors snapped with shapely.snap; no mismatched borders, no holes
inputs: bundled world data (load_world)
---

The build script of the bundled data gets one step:

```python
tree = shapely.STRtree(geometry)
for i, j in zip(*tree.query(geometry, predicate="dwithin", distance=SNAP_TOLERANCE), strict=True):
    if i != j:
        out[i] = shapely.snap(out[i], out[j], SNAP_TOLERANCE)
```

![](snap_zoom.png)

| | before | after |
|---|---|---|
| Rows with mismatched borders | 4 | 0 |
| Holes after dissolving the continents | 2 | 0 |

Four countries change; no visible difference at map scale.
