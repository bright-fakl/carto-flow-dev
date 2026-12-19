---
title: Holes that the projection closes, and split of a GeometryCollection
description: What remains of issue 346 after PR 347
kind: pr
pr: 349
url: https://github.com/bright-fakl/carto-flow/pull/349
topic: projection
project: carto-flow
branch: fix/346-reprojection-collapse
base: fix/voronoi-constrain-empty-345
date: 2026-12-19
before: Africa's mainland becomes a line when the reprojection closes its thin hole; the sphere mode rejects a valid region; split gives one part all of the area for some collections
after: the hole is removed and the region keeps its area; split and shrink use the polygons of a collection
inputs: dissolved continents of load_world (EPSG:5070), a box with Africa's thin hole (sphere), a nested GeometryCollection of two squares
---

PR 347 fixes the reported case, where rounding the projected coordinates closes a hole of 4.6e-6 m2 in the dissolved
Africa. This pull request is stacked on it. All "before" panels show the branch of PR 347.

## The reprojection closes the hole

In EPSG:5070 the hole collapses in the reprojection, before any rounding.

```python
world = load_world()
africa = world[world.continent == "Africa"][["continent", "pop_est", "geometry"]].dissolve(
    "continent", aggfunc="sum"
).reset_index()
create_noncontiguous_cartogram(africa, "pop_est", projection="EPSG:5070")
```

Before, the result is a `GeometryCollection`: Madagascar and a ring. EPSG:5070 is a projection for the United States, so
the shape of Africa is strongly distorted in it.

![Non-contiguous cartogram of Africa in EPSG:5070, input outline in gray](noncontiguous_5070.png)

With a flow morph first (Africa and South America, grid 128), which raised before:

![Flow morph followed by a non-contiguous cartogram](flow_then_noncontiguous_5070.png)

## Sphere mode

A box around Africa's thin hole, whose local projection closes the hole. Before, the call raised
`ValueError: invalid input`.

```python
create_noncontiguous_cartogram(frame, "v", projection="sphere")
```

![Box with a thin hole, sphere mode](sphere_hole.png)

## split and shrink with a GeometryCollection

A separate change. With polygons and lines only, `split` already gave correct areas. It did not for a collection that
holds a ring, a `MultiPolygon` or another collection, and `shrink` and the radial strategies raised for a ring.

```python
collection = GeometryCollection([MultiPolygon([box(0, 0, 2, 2)]), GeometryCollection([box(3, 0, 4, 1)])])
split(collection, [0.5, 0.5])
```

![split of a nested collection, input outline in black](split_collection.png)

## Effect on other results

The converted geometries of the world countries, continents and US states in EPSG:8857, 6933, 5070, ESRI:54009 and
"auto" differ from PR 347 only for Africa in EPSG:5070.
