---
title: "Map model, step 5: the Voronoi cartogram takes a result"
description: A cartogram result can be passed to the Voronoi cartogram; after a pre-morph on the sphere the regions are read from the state of the morph
kind: pr
pr: 441
url: https://github.com/bright-fakl/carto-flow/pull/441
topic: voronoi
project: carto-flow
branch: feat/map-model-voronoi
base: main
date: 2026-12-24
related: map-model-plan, map-model-step4-pr
before: the input is a GeoDataFrame
after: the input is a GeoDataFrame or a result
inputs: bundled US states and world countries
---

## Short answer

- `create_voronoi_cartogram(result, ...)` works. With `projection="auto"` it continues in the coordinates of the
  result; with any other value the regions are exactly its `to_geodataframe()`.
- The landmarks of the result are placed in the cells unless `landmarks=` is given.
- GeoDataFrame input gives the same cells as before. The exception is `premorph=True` on the sphere, where the
  differences are no larger than the method's sensitivity to tiny changes of the input (world).

```python
flow = create_flow_cartogram(states, "Population")
cells = create_voronoi_cartogram(flow, weights="Population")
```

## Landmarks of a result

Without `landmarks=`, `Voronoi(result)` takes `result.landmarks`, the positions the result left them at, and places
them in the cells. This holds for any `projection`, also for a plane result computed on the sphere. `landmarks={}`
takes none. Sets of lines, which the Voronoi cartogram cannot place, are left out with a warning.

![Landmarks](landmarks.png)

Tested with point and polygon landmarks on plane, projected and sphere flow results: the positions equal those from the
exported polygons with `landmarks=result.landmarks`, and differ from those of the original landmarks.

## A flow result in the plane

US states in longitude and latitude; the flow runs in an equal-area projection centered on the input. The input
outline is drawn in black over each Voronoi result.

![Plane chain](chain_plane.png)

| Voronoi(flow) compared with | Difference per cell, median / largest |
|---|---|
| polygons, in the projection of the flow | 1e-8 / 6e-7 of the cell area |
| polygons, `projection="auto"` | 15 % / 191 % |
| equal-area input, polygons with `"auto"` | none |

With `"auto"`, the polygons of a result are projected around the middle of the *result*, not of the input. The
projection differs a little and the relaxation settles in a different arrangement. Both runs meet the area tolerance.
With `generator_anchor=0.25`, `Voronoi(flow)` gives bit for bit the cells of `premorph` with the options of the flow.

## A flow result on the sphere

![Sphere chain](chain_sphere.png)

The exported polygons have straight edges in longitude and latitude; the state has shortest paths.
For US states the two runs differ by 0.7 % of a cell's area (median, 5 % at most). For the world countries by
population, any change of the outline gives a different arrangement of the small cells (median difference above 100 %
of a cell's area); mean area errors are below 0.03 % in both.

## Pre-morph on the sphere

Before, the morphed regions were converted from the equal-area plane to longitude and latitude. Now they are read
from the state of the morph, with points at the same spacing.

![Pre-morph](premorph.png)

| Input | Difference of the cells from the base, median / largest | Mean area error, base / branch |
|---|---|---|
| continents | 0.01 % / 0.05 % | 0.046 / 0.049 % |
| US states | 0.04 % / 1.2 % | 0.006 / 0.006 % |
| world countries | 1.7 % / 199 % | 0.004 / 0.012 % |
| world countries, base against base with the input scaled by 1 - 1e-11 | 2.9 % / 203 % | 0.004 / 0.004 % |

Run time and peak memory of these runs are unchanged (0.74 GB; 1 to 3 s per run). Pre-morph in the plane and runs
without pre-morph are bit for bit as before.

## What a plane result does in a sphere computation

The plan does not say. Here it is its polygons: the table is converted to longitude and latitude and its edges are
read as shortest paths between its points. No points are added along the straight lines of the plane, except where the
result's coordinate system is projected (every 25 km, as for any projected input).

## Open points

- A result with self-intersecting regions (the world by population has two) raises the same error as its table.
  `premorph=True` repairs such regions; passing a result does not.
- The cells are not stored as a map. The returned result is passed on like any result.
- The pre-morph does not apply to a passed result, and no anchor is applied unless the backend sets one.

Figures: `figures.py`.
