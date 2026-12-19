---
title: Projecting without rounding, so that no region turns into a line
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

The dissolved Africa has a triangular hole 15 km long and less than a nanometer wide, left over from floating-point arithmetic in the dissolve. Projected coordinates were rounded to 1 mm, and to 1 m when any region was split at longitude 180. Rounding left the hole with two points, and `shapely.segmentize` then returned the outer ring as a line.

## Fix

No rounding. Vertices added along a shared edge are computed from the same end in both directions:

```python
backwards = (start[:, 0] > end[:, 0]) | ((start[:, 0] == end[:, 0]) & (start[:, 1] > end[:, 1]))
first = np.where(backwards[:, None], end, start)
last = np.where(backwards[:, None], start, end)
```

A region split at longitude 180 is joined only where the projection puts both sides in the same place. Both sides get the same vertices before projecting.

## Compared with main

Countries, continents and US states in EPSG:8857, 6933, 5070 and auto:

| | main | branch |
|---|---|---|
| World countries, rows with mismatched borders | 9 to 11 | 3 |
| Europe, rows with mismatched borders | 0 to 3 | 0 |
| Dissolved continents, regions losing area | 1 | 0 |

The differences in borders are millimeters to meters and not visible at map scale, so there are no figures of them.

## Regions as computed on

Black lines are the input outline. Before, only Madagascar is left of Africa.

![](fig_forward.png)

## Voronoi cartogram

![](fig_voronoi.png)

## Noncontiguous cartogram

This returned a wrong result without an error before.

![](fig_noncontiguous.png)

## Not covered

- The reprojection itself can close the same hole (continents in EPSG:5070, sphere mode); see PR 349.
- The sphere mode's local projection still rounds a region split at longitude 180 to 1 m.
- Flow, symbol and pre-morphed Voronoi cartograms of these continents in EPSG:8857 raise because results reach beyond the outline of the map.
