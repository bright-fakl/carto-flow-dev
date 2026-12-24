---
pr: 447
url: https://github.com/bright-fakl/carto-flow/pull/447
issue: 433
title: size_max_value gives a common symbol size scale
description: size_max_value was canceled by the size normalization, so two datasets got the same scale. With it, a symbol of that value now has the area of the mean region, with both normalization modes.
kind: pr
topic: symbol
base: main
branch: fix/size-max-value-scale
date: 2026-12-24 12:00
before: main @ f8bf078
after: fix/size-max-value-scale @ 1b7d933
inputs: contiguous US states (bundled, EPSG:5070) with state population of 1900 and 2020; world (bundled) on the sphere; sample cities as point input.
---

## Call

```python
largest = max(gdf["p1900"].max(), gdf["p2020"].max())
a = create_symbol_cartogram(gdf, "p1900", size_max_value=largest)
b = create_symbol_cartogram(gdf, "p2020", size_max_value=largest)
```

## Tiles layout

Before, the largest symbol of 1900 and of 2020 both fill a tile. After, they share one scale.

![tiles layout before and after](before_after_tiles.png)

## Packing layout

Before, both maps cover the whole area (`"total"` normalization). After, 2020 covers 17 % and 1900 4 %. The packing
layout draws small symbols toward the middle, as it does with `size_normalization="max"`.

![packing layout before and after](before_after.png)

## Measured

Largest radius for some values over that for four times the values, both with the same `size_max_value`:

| input | layouts, normalization | before | after |
|---|---|---|---|
| US states | packing, centroid, tiles; total and max | 1.0 | 0.5 |
| world, sphere | packing, centroid, tiles; total and max | 1.0 | 0.5 |
| cities, point input, sphere | packing, centroid | 1.0 | 0.5 |

Largest radius for 2020 after the change (packing), km: plane 227.75, after a flow pre-morph 227.73, Web Mercator
input 227.75, Texas without a value 227.75.

## What differs between maps

The anchor area comes from the input: other geometries (or a projection with other areas), another total of
`tile_count` (and, with `tile_count`, rows without a value), or point input with another boundary or number of points.

## Open choice

With `size_max_value`, `"total"` behaves as `"max"`: a symbol of `size_max_value` has the mean region area. A dataset
far below that value therefore covers little of the map. A different anchor area would change one line.

## Not measured

Layouts given as custom classes; presets other than the defaults.

Scripts: `figure.py` and `figure_tiles.py` (run with the source tree of each side on `PYTHONPATH`), `plot.py`,
`checks.py`.
