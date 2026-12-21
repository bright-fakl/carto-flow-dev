---
title: Point input without Voronoi cell areas
description: Point input returns positions, a neighbor graph and the area to cover; layouts declare which polygons of the points they read.
kind: pr
pr: 363
url: https://github.com/bright-fakl/carto-flow/pull/363
topic: symbol
project: carto-flow
branch: feat/point-shapes
base: main
date: 2026-12-20
before: fig_before_after.png (left column)
after: fig_before_after.png (right column)
inputs: 25 random points in a 10 x 10 boundary, lognormal sizes
---

# Point input without Voronoi cell areas

## What was missing

Point input turned every point into a Voronoi cell of the boundary and ran the layouts on the cells as if they were polygons. The areas and centroids of the cells depend on where the other points lie, not on the point or its size. The `centroid`, `packing` and `flow_density` layouts used the cells only for the neighbors and, through their total and mean area, for the size normalization. With `group_by` and `collapse_group` the cell areas also weighted the pull toward the group. The `tiles` layout used the cell shapes as regions.

## Design

Point input is a step that is independent of the layouts. It returns a `PointInput` with the positions (the points), the adjacency, `total_area` (the area of the boundary), the bounds, the boundary and the name of the shape strategy. `prepare_layout_data(points=...)` normalizes the sizes by `total_area` and the number of points, and weights `collapse_group` by the symbol areas, so no cell area is read.

Layouts declare what they need as class attributes, as they do for `supports_group_by`:

- `point_shapes`: the default, `"none"` unless the layout says otherwise.
- `point_shapes_accepted`: the values the layout can run with.

`create_layout` reads both and does not name a layout. The option `point_shapes=` overrides the default and is validated against the accepted values. Strategies are functions `(positions, radii, boundary) -> polygons` in a dictionary, so a new one is a drop-in:

| Strategy | Polygons |
| --- | --- |
| `none` | none; positions and neighbors only |
| `disk` | a disk centered on the point with the area of its symbols |
| `cell` | the Voronoi cell clipped to the boundary (the earlier behavior) |

Neighbors without polygons are the Gabriel edges that lie in the boundary. This graph is binary only, so a weighted `adjacency_mode` raises with points. The `centroid`, `packing` and `flow_density` layouts use `none`; the `tiles` layout uses `cell` and accepts `disk`. Polygon input is unchanged.

```python
cartogram = create_symbol_cartogram(
    stations, "riders", layout="tiles", boundary=country, point_shapes="disk"
)
```

## Results

Median distance of a symbol from its point, in symbol radii, for three seeds of 25 random points in a 10 x 10 boundary. Left column of the figure: before; right column: after. The input points and the boundary are drawn in every panel.

| Layout | Before | After |
| --- | --- | --- |
| centroid | 1.31 / 0.95 / 1.46 | unchanged |
| flow_density | unchanged | unchanged |
| packing | 1.71 / 1.41 / 1.50 | 1.21 / 1.05 / 1.56 |
| tiles, cell | unchanged | unchanged |
| tiles, disk | | 2.09 / 1.70 / 2.42 |

The `centroid` and `flow_density` layouts never read the cell shapes, so their results do not change. The `packing` layout changes because its neighbors are now the Gabriel graph and no longer the cell adjacency.

![Before and after](fig_before_after.png)

The shift stays at 1 to 2 symbol radii for every strategy. With `size_normalization="total"` the symbols cover the boundary, so overlap removal moves them. With `"max"` the `centroid` layout drops from 1.07 to 0.56; `packing` and `flow_density` do not follow (1.15 to 1.07, and 1.30 to 1.70).

Tiles, cell against disk, five seeds, in tile radii:

| Points | Shift, cell / disk | Fill of the boundary, cell / disk |
| --- | --- | --- |
| uniform, 25 | 1.26 / 1.30 | 0.90 / 0.83 |
| uniform, 60 | 1.39 / 1.60 | 0.91 / 0.88 |
| clustered, 25 | 1.70 / 1.53 | 0.92 / 0.76 |
| clustered, 60 | 2.25 / 2.20 | 0.91 / 0.79 |

The cell is no worse on fill or shift in most cases, so it stays the default.

## Checks

- Polygon input: the symbols are bit-identical to main for all four layouts, with and without `group_by`.
- 54 new tests, among them one parametrized test over every registered layout and every strategy it accepts, so a layout added later is covered. The earlier point-input, sphere, tiles and style tests pass.
- mypy and pre-commit are clean; the docstring examples run.
- CI failed on Python 3.10 only, on three type errors that the older numpy stubs report; the arrays are now annotated.

## Not covered

- The sphere (PR 348 is updated on top of this).
- The tiles layout does not anchor tiles to their points better with `disk`: its tile cost and land parts still follow the region shapes.

## Decisions for the user

1. Disk scale: disks follow the symbol normalization (`total`: the disk areas sum to the boundary area; `max`: the largest disk has the area of the boundary divided by the number of points). There is no radius option.
2. Absolute symbol size: no option sets an absolute radius today. A `size_factor` multiplier applied after the normalization would affect sizes and disks.
3. Whether point input should default to `size_normalization="max"`.
