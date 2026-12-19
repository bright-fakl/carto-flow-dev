---
title: A GeometryCollection is read as the polygons in it
description: The cartogram functions treat collections the same way
kind: pr
pr: 353
url: https://github.com/bright-fakl/carto-flow/pull/353
topic: input
project: carto-flow
branch: fix/geometry-collections
base: main
date: 2026-12-19
before: unclear errors, collections in results, or all area in one part of split
after: every function uses the polygons of a collection
inputs: two squares as a nested collection and as polygons with a line
---

```python
collection = GeometryCollection([MultiPolygon([box(0, 0, 2, 2)]), GeometryCollection([box(3, 0, 4, 1)])])
split(collection, [0.5, 0.5])
```

![](split_collection.png)

| Function on main | Polygons and a line | Nested collection |
|---|---|---|
| Voronoi, symbol (packing, centroid), dot density, partition, shrink | works | works |
| Non-contiguous | returns a collection | returns a collection |
| Symbol (tiles) | IndexError | works |
| split | works | areas 0 and 5 |
| Flow | error | error |
| Compaction | error | error |

With the change, all give the result of the polygons alone.
