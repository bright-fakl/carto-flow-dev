---
pr: 447
url: https://github.com/bright-fakl/carto-flow/pull/447
issue: 433
title: size_reference replaces size_normalization and size_max_value
description: One option names the value whose symbol fills a cell ("max", "mean" or a number). A number sets a size scale that two datasets share; size_max_value was canceled by the scaling to the data.
kind: pr
topic: symbol
base: main
branch: fix/size-max-value-scale
date: 2026-12-24 12:00
before: main @ f8bf078
after: fix/size-max-value-scale @ 818abf9
inputs: contiguous US states (bundled, EPSG:5070) with state population of 1900 and 2020; world (bundled) on the sphere; sample cities as point input.
---

## Call

```python
largest = max(gdf["p1900"].max(), gdf["p2020"].max())
a = create_symbol_cartogram(gdf, "p1900", size_reference=largest)
b = create_symbol_cartogram(gdf, "p2020", size_reference=largest)
```

## The option

| before | now | output |
|---|---|---|
| `size_normalization="total"` | `size_reference="mean"` | identical |
| `size_normalization="max"` | `size_reference="max"` | identical |
| `size_max_value=v` | `size_reference=v` | a symbol of `v` fills a cell; on main `v` only limited the values |
| neither | neither | identical: the default of the layout |

A cell is a region of mean area, or a tile. `size_clip` applies only with a number.

`compute_symbol_sizes(values, *, scale="sqrt", size_reference="max", unit_size=1.0, size_clip=True)` takes the same option:
a value equal to the reference gets the radius `unit_size`. It replaces `target_max_size` and `size_max_value`. The data
the layouts read is bit-identical before and after this change (1216 cases).

## Tiles layout

`size_max_value=largest` before, `size_reference=largest` after. Before, the largest symbol of 1900 and of 2020 both
fill a tile. After, the two maps share one scale.

![tiles layout before and after](before_after_tiles.png)

## Packing layout

Before, both maps cover the whole area (the values were rescaled to it). After, 2020 covers 17 % and 1900 4 %. The
packing layout draws small symbols toward the middle, as it does with `"max"`.

![packing layout before and after](before_after.png)

## Measured

Equivalent calls give bit-identical symbols: 42 cases for `"max"`, `"mean"` and the default (against main), 12 cases
for a number (against the branch before the merge of the two options). Cases: packing, centroid, tiles and flow density
on US states, `tile_count` with both expansions, world on the sphere, city points, uniform sizes, the two presets.

Largest radius for some values over that for four times the values, both with the same number:

| input | layouts | main (`size_max_value`) | after |
|---|---|---|---|
| US states | packing, centroid, tiles | 1.0 | 0.5 |
| world, sphere | packing, centroid, tiles | 1.0 | 0.5 |
| cities, point input, sphere | packing, centroid | 1.0 | 0.5 |

Largest radius for 2020 with the number (packing), km: plane 227.75, after a flow pre-morph 227.73, Web Mercator
input 227.75, Texas without a value 227.75.

## What differs between maps with the same number

The area of a cell comes from the input: other geometries (or a projection with other areas), another total of
`tile_count` (and, with `tile_count`, rows without a value), or point input with another boundary or number of points.

## Not measured

Layouts given as custom classes. The gallery examples and notebooks were renamed, not re-run.

Scripts: `figure.py` and `figure_tiles.py` (`before` with the main source tree on `PYTHONPATH`, `after` with the branch),
`plot.py`, `checks.py`.
