---
title: Area of an empty geometry
description: The area kernel read two vertices outside of an empty ring and could return nan.
kind: pr
pr: 344
url: https://github.com/bright-fakl/carto-flow/pull/344
topic: geometry utilities
project: carto-flow
branch: fix/empty-ring-area
base: main
date: 2026-12-19
before: the area of an empty geometry is whatever is in neighboring memory
after: it is 0
inputs: one empty polygon; a ring of no vertices between two vertices
---

```python
unpack_geometries([shapely.Polygon()]).compute_areas(use_parallel=False)  # [0.]
```

The shoelace sum closes a ring with the edge from its last vertex to its first. Without vertices, those two indices
point outside the ring:

```python
if size <= 0:  # an empty geometry: closing the ring would read outside of it
    return 0.0
```

CI on main failed once on Python 3.12 with `nan`. No figures: areas of geometries with vertices are unchanged.
