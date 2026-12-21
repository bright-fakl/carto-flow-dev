---
title: Rectangles with an aspect ratio per region in the centroid and packing layouts
description: aspect as a column, an array or a ratio derived from the geometry (geometry, bbox, moments), per-region rectangles in the result, and a check that circles, squares and single-ratio rectangles are unchanged
kind: pr
pr: 383
url: https://github.com/bright-fakl/carto-flow/pull/383
topic: symbol
project: carto-flow
branch: feat/rectangle-aspects
base: main
date: 2026-12-21
before: origin/main
after: feat/rectangle-aspects
inputs: US states (lower 48, and with Alaska and Hawaii), Europe, 44 identity runs on US states, Europe, world, cities, group_by, tile_count, sphere
---

# Rectangles with an aspect ratio per region

## What changed

`aspect` of `create_layout` and `create_symbol_cartogram` also accepts the name of a column, an array with one ratio per row, and `"geometry"`, `"bbox"`, `"moments"`. The ratios reach the pair geometry as per-symbol extents (`symbol_extents` broadcasts a number, so one code path), the result carries them as `LayoutResult.aspects` (None when all symbols share one ratio), and `symbol_of(i)` returns one `RectangleSymbol` per ratio, so styling, plotting and `to_geodataframe` draw each region with its own rectangle.

```python
import carto_flow.symbol_cartogram as smb

carto = smb.create_symbol_cartogram(
    states, "pop", aspect="bbox", layout=smb.PackingLayout(shape="rectangle")
)
carto.layout_result.aspects        # one ratio per symbol
carto.layout_result.symbol_of(0)   # RectangleSymbol(aspect of symbol 0)
```

| `aspect` | Ratio of each region |
| --- | --- |
| number | the same for all |
| column name, array | the given value (finite, positive); rows left out leave out their value |
| `"geometry"` | bounding box of the largest polygon, not clipped |
| `"bbox"` | bounding box of the whole region, clipped to 1/3..3 |
| `"moments"` | sqrt(variance x / variance y) of the area, clipped to 1/3..3 |

Errors: geometry-derived names raise for point input; any ratio other than 1, a column or a name raises for squares, circles and layouts without `supports_aspect`; per-region rectangles raise on the sphere.

## Results of circles, squares and one ratio are unchanged

44 runs on origin/main and on this branch (positions, scales, symbol geometry): US states, Europe, world, 60 cities with a boundary, coincident cities, world with `group_by`, US states with `tile_count`, world on the sphere; centroid and packing; circle, square and rectangle with `aspect=1.6` (none for square and rectangle on the sphere). All 44 are bit-identical, so there are no before / after figures for them.

## Real data

The three derived modes and a made-up column (`exp(sin(1.7 i))`, 0.37..2.7), default push rule, spacing 0.05. No run had overlaps and all converged. The implementation agrees with the independent one from the study to 1e-15.

Displacement (mean distance from the region centroid, in units of the root of the mean symbol area) / adjacency kept / mean angle change in degrees:

| | US (lower 48), packing | US, centroid | Europe, packing | Europe, centroid |
| --- | --- | --- | --- | --- |
| `"geometry"` | 0.92 / 0.51 / 11.3 | 0.51 / 0.46 / 15.0 | 1.40 / 0.60 / 12.0 | 1.01 / 0.50 / 18.6 |
| `"bbox"` | 0.92 / 0.50 / 11.4 | 0.51 / 0.46 / 15.0 | 1.37 / 0.62 / 11.4 | 0.97 / 0.50 / 20.2 |
| `"moments"` | 0.88 / 0.53 / 12.7 | 0.50 / 0.48 / 15.1 | 1.34 / 0.65 / 10.9 | 0.94 / 0.51 / 20.2 |
| column | 0.89 / 0.53 / 13.5 | 0.55 / 0.43 / 15.9 | 1.50 / 0.55 / 12.5 | 0.88 / 0.50 / 22.1 |

The input is the first panel of each row; the figures are 2 rows (packing, centroid) of input, geometry, bbox, moments, column. The Europe input panel is cropped to the mainland parts (the input includes overseas territories of European countries).

![US states](modes_us.png)

![Europe](modes_europe.png)

### Ratios of multipart regions (US states with Alaska and Hawaii, Albers; Europe, Equal Earth)

| Region | geometry | bbox | moments |
| --- | --- | --- | --- |
| Hawaii | 0.94 | 0.48 | 0.38 (clipped) |
| Alaska | 0.91 | 0.91 | 1.06 |
| Michigan | 0.95 | 0.95 | 0.85 |
| Norway | 1.67 | 1.14 | 0.91 |
| France | 1.10 | 1.03 | 1.03 |
| Denmark | 0.79 | 1.30 | 1.50 |
| Greece | 0.86 | 0.74 | 0.63 |
| Russia | 3.52 | 3.00 (clipped) | 3.00 (clipped) |
| Iceland | 3.13 | 3.00 (clipped) | 3.00 (clipped) |

- `"geometry"` follows the main polygon: Hawaii gets the ratio of the big island (0.94), not of the chain (0.48 with `"bbox"`); Norway gets the mainland ratio, not the one that reaches Svalbard. This dataset has Alaska and Michigan as one polygon each, so the three modes agree for them (Michigan-like splits do not occur in this input).
- Clipping acts where expected: in Europe two regions for `"bbox"` and three for `"moments"` (Russia, Iceland, Latvia), in US states (with Alaska and Hawaii) one for `"moments"` (Hawaii). `"geometry"` is unclipped: Russia 3.52.
- `"moments"` is smoother than the boxes for regions with spread-out parts (Denmark 1.50 against 0.79 for its largest polygon); it differs most where the mass is not where the box is.
- The ratio depends on the coordinate system of the input: the geometry-derived modes read the polygons in the coordinates the layout runs in (the equal-area projection chosen by `projection="auto"`).

## Not in this pull request

Ellipses (issue 381), oriented boxes on the sphere. `demers_cartogram` (the preset the study calls `preset_demers`) is unchanged: it fixes `shape="square"` and `Styling(symbol="square")` and takes no aspect; see the open question in the pull request.
