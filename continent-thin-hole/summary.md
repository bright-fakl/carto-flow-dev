---
title: Thin holes no longer lose a region in projected computations
description: Voronoi cartogram of the continents raised AttributeError in an equal-area projection
kind: pr
pr: 347
url: https://github.com/bright-fakl/carto-flow/pull/347
topic: projection
project: carto-flow
branch: fix/voronoi-constrain-empty-345
base: main
date: 2026-12-19
before: main at 9ddba6e
after: fix/voronoi-constrain-empty-345
inputs: bundled world data dissolved by continent (without Antarctica and Seven seas), EPSG:8857, weights pop_est
---

## Cause

The dissolved Africa has a hole of 4.6e-6 m². Rounding to the 1 m grid used for regions split at longitude 180 collapses it to two points, and `shapely.segmentize` then returns the outer ring as a `LinearRing`. Africa's mainland became a line, the union of the regions a `GeometryCollection` with no boundary.

```python
def _snap_to_grid(geometries, grid):
    geometries = np.asarray(geometries, dtype=object)
    snapped = shapely.transform(geometries, lambda coordinates: np.round(coordinates / grid) * grid)
    broken = shapely.is_valid(geometries) & ~shapely.is_valid(snapped)
    snapped[broken] = shapely.make_valid(snapped[broken], method="structure", keep_collapsed=False)
    return snapped
```

## Regions as computed on

Black lines are the input outline. Before, only Madagascar is left of Africa.

![](fig_forward.png)

## Voronoi cartogram

![](fig_voronoi.png)

## Noncontiguous cartogram

This returned a wrong result without an error before.

![](fig_noncontiguous.png)

## Not covered

- Flow, symbol and pre-morphed Voronoi cartograms of these continents in EPSG:8857 raise because results reach beyond the outline of the map (also on main with the hole removed by hand).
- The 1 m grid can turn a sub-meter gap between regions into an overlap warning (Africa and Asia here).
