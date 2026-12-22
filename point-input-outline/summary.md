---
title: Point input - pass an outline of the land for sparse points
description: Without an outline, neighbor edges cross the oceans and symbols are sized for the whole earth. The point input how-to and the boundary docstrings now say to pass one.
kind: pr
pr: 394
url: https://github.com/bright-fakl/carto-flow/pull/394
topic: symbol
project: carto-flow
branch: docs/point-input-outline
base: main
date: 2026-12-22
before: main @ 34ad6f6
after: docs/point-input-outline @ 8e36e7e
inputs: 243 bundled world cities sized by population, packing layout on the sphere, with and without the bundled country outlines
---

## Change

Documentation only. The layouts are unchanged; the figure compares two ways of calling them.

## Measurements

The mean latitude of the input points is 18.1 (all 243) and 19.7 (the 213 inside the country outlines).

| size_normalization | boundary | circles | mean latitude | median distance from the point | mean separation of pairs more than 60 degrees apart (input about 100) |
|---|---|---|---|---|---|
| "max" | whole earth | 243 | 40.4 | 25.1 degrees | 51 |
| "max" | land | 213 | 30.9 | 13.6 degrees | 80 |
| "total" (default) | whole earth | 243 | 8.1 | 20.5 degrees | 107 |
| "total" (default) | land | 213 | 22.8 | 6.8 degrees | 94 |

The contraction of the continents appears with "max". With the default "total" the symbols sized for the whole earth
overlap (367 pairs) and the continents do not contract.

## Which effect comes from the neighbor edges

The same symbol sizes with different neighbor pairs, without an outline:

| size_normalization | neighbor pairs | median distance from the point |
|---|---|---|
| "max" | as computed | 25.1 degrees |
| "max" | none | 2.3 degrees |
| "total" | as computed | 20.5 degrees |
| "total" | none | 18.3 degrees |

With small symbols the edges cause the movement. With the default sizes the size of the symbols does.

## Points outside the outline

The country outlines are coarse: 30 of the 243 cities lie outside them and are left out. A buffer of 1 degree keeps 9
of them. A buffer of 3 degrees keeps 15 and adds edges up to 74 degrees long.

figure: point-input-outline.png — Input points, the layout without an outline and with the land outline. Red crosses: cities left out.
