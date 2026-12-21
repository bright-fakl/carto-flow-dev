---
title: Rectangles with one aspect ratio in the centroid and packing layouts
description: shape="rectangle" with aspect=, the push_rule option, and a check that circles and squares are unchanged
kind: pr
pr: 378
url: https://github.com/bright-fakl/carto-flow/pull/378
topic: symbol
project: carto-flow
branch: feat/rectangle-symbols
base: main
date: 2026-12-21
before: origin/main
after: feat/rectangle-symbols
inputs: US states, Europe, world countries, cities with a boundary, cities with coincident points, world with group_by, US states with tile_count, world on the sphere
---

# Rectangles with one aspect ratio in the centroid and packing layouts

## What changed

`CentroidLayout` and `PackingLayout` accept `shape="rectangle"`. The width / height ratio is the data argument `aspect` of `create_layout` (a number, the same for all symbols); the area of each rectangle stays proportional to its value and equals the area of the circle it replaces. The canonical symbol is `RectangleSymbol(aspect)`. `shape="square"` is the rectangle with the aspect 1 under its own name (same polygon, same serialized `SquareSymbol`, identical results); the default `aspect` of a rectangle is 1. One function (`check_aspect_support`) holds the rule: `aspect=1` is accepted for every layout and shape; another value raises for `shape="square"` (the message points to `"rectangle"`), for circles (no aspect; ellipses are planned) and for layouts that do not declare `supports_aspect`. A new option `push_rule`, valid for every shape, sets the line along which overlapping boxes are pushed apart; circles ignore it (the three values give identical positions for circles: maximum difference 0 on US states and Europe, both layouts). Rectangles raise on the sphere, like squares.

```python
import carto_flow.symbol_cartogram as smb

result = smb.create_layout(
    states, "pop", aspect=1.6,
    layout=smb.PackingLayout(shape="rectangle", push_rule="axis"),
)
cartogram = result.style(symbol=smb.RectangleSymbol(1.6))
```

| `push_rule` | Pushed along |
| --- | --- |
| `"axis"` (default) | the axis with the largest offset relative to the extent of the pair (squares already used this) |
| `"axis_min"` | the axis with the smaller penetration |
| `"line"` | the line between the centers |

## Results of circles and squares are unchanged

30 runs on main and on this branch were compared (positions, scales and symbol geometry): US states, Europe, world countries, 60 cities with a boundary, cities with coincident points, world with `group_by`, US states with `tile_count`, and the world on the sphere; both layouts, circle and square (no square on the sphere), compared again after the square became the rectangle with the aspect 1. All 30 are identical, so there are no before / after figures for these shapes.

## Rectangles with the three rules

Ratio 1.6, spacing 0.05 (default), US states and Europe. The input is the first column. Displacement is the mean distance from the region centroid in units of the square root of the mean symbol area. No run had overlaps and all converged.

| | US states, packing | US states, centroid | Europe, packing | Europe, centroid |
| --- | --- | --- | --- | --- |
| `"axis"` | 1.03 | 0.56 | 1.60 | 1.16 |
| `"axis_min"` | 1.02 | 0.60 | 1.45 | 0.89 |
| `"line"` | 0.87 | 0.44 | 1.35 | 0.72 |

US states:

![US states, three rules, packing and centroid](rules_us.png)

Europe (the input includes overseas territories of European countries):

![Europe, three rules, packing and centroid](rules_europe.png)

## Ratios

The packing layout with the default rule on a circle, a square, ratios 0.625 and 1.6, and the ratio of the extent of the whole input (1.62 for US states, 3.13 for Europe), which the user computes from `gdf.total_bounds`. Ratios derived from each region are part of the next PR.

![US states, ratios](ratios_us.png)

![Europe, ratios](ratios_europe.png)

## Observations

- The packing layout with `"line"` is much more sensitive to rounding than the other rules: changing the ratio by a relative 1e-15 moves symbols by about 0.5 symbol sizes with `"line"`, by 0.002 with `"axis"` and 0.0003 with `"axis_min"`. The circle layout moves by 0.02 for a relative change of 1e-14 of one value. A test of mirror symmetry (swap x and y, use 1 / aspect) therefore holds with a tolerance for the centroid layout and for the packing layout with the axis rules, and exactly at `aspect=1`; for the packing layout with `"line"` there is none.
- `tests/test_symbol_point_shapes.py` has two failing tests on main (`TestEveryLayoutAndStrategyOnTheSphere`, tiles layout with point input on the sphere raise); not related to this change.

## Not in this pull request

A column, an array or a geometry-derived `aspect`, per-region ratios in the result, the point-input error for geometry-derived values, the `preset_demers` change and ellipses with one ratio are left for the per-region pull request (issue 164) and a follow-up.
