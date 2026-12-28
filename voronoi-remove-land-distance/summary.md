---
title: "Voronoi cartogram: land distance is removed"
description: distance_mode="geodesic" is gone; what a user of it gets now, on the US states and Europe.
kind: pr
pr: 530
url: https://github.com/bright-fakl/carto-flow/pull/530
topic: voronoi-flat
project: carto-flow
branch: feat/remove-land-distance
base: main
date: 2026-12-28
before: states.png
after: states.png
inputs: US states, Europe without Russia
---

## Cause

Land distance measured distance over a grid of land pixels, one step to each of 4 neighbors, which is city-block distance and not straight-line distance over land. It could not control areas (weights were ignored), results changed strongly with the grid size, and it did not prevent cut-off land completely.

## Change

`RasterBackend(distance_mode=...)`, `output_resolution`, `cell_smoothing_px`, `geodesic_debug` and the module `voronoi_cartogram.geodesic` are removed. Old calls get an error that says the feature was removed. All distances are straight lines. There is no replacement: a cell can take land on the other side of a bay or lake.

## What users of land distance get now

Each figure shows the input, land distance as computed before the change, the default (equal areas) and plain cells (`ExactBackend`). The second row is the area in the red box, with the input borders dashed. "Cut off" is the share of a cell outside its largest connected part, so islands count.

### US states

![US states](states.png)

The default gives equal areas, and one cell takes land across Lake Michigan (28 % of that cell). Land distance kept the cells on either side of the lake apart, with a largest area error of 90 % and diagonal borders from the city-block metric.

### Europe

![Europe](europe.png)

Land distance had a largest area error of 306 %. The default has equal areas and more cells with a cut-off part (7 against 4), the largest share being 45 % against 33 %.

| Map | Run | Largest area error | Cells cut off over 1 % | Largest share cut off |
|---|---|---|---|---|
| US states | land distance (removed) | 90 % | 2 | 4 % |
| US states | default | 0.1 % | 1 | 28 % |
| US states | plain cells | 47 % | 2 | 39 % |
| Europe | land distance (removed) | 306 % | 4 | 33 % |
| Europe | default | 0.2 % | 7 | 45 % |
| Europe | plain cells | 69 % | 4 | 29 % |

## Other settings

Positions, cells and metrics on the US states are identical (bit for bit) before and after for: default, weighted, elastic, elastic weighted, plain (`area_equalizer_rate=0`), topology repair, premorph, `ExactBackend`, sphere and sphere weighted. A saved result of a land-distance run loads and plots after the change.
