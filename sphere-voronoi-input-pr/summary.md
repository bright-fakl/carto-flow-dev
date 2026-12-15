---
title: "Voronoi on the sphere: longitudes from 0 to 360, weights no cells can follow (G17)"
description: Wrapped longitudes, and an error for weights above what a hemisphere holds.
kind: pr
pr: 305
url: https://github.com/bright-fakl/carto-flow/pull/305
topic: voronoi
project: carto-flow
branch: fix/voronoi-sphere
base: main
date: 2026-12-15 21:00
before: main @ d3fff95
after: fix/voronoi-sphere @ 79be2b5
inputs: the ten most populous countries; Africa, Asia and Europe as continents
---

## Changes

| case | before | after |
|---|---|---|
| ten most populous countries, longitudes from 0 to 360, `boundary="union"` | mean area error 39 % | 0.16 %, the same as with longitudes from -180 to 180 |
| weights that ask a cell for half of the earth or more with `boundary="bbox"`, such as continents weighted by population | diverges: overlapping cells, areas wrong by up to 4e7 %, or `ValueError: cannot convert float NaN to integer` | `ValueError` that names the rows and their shares |

- A cell is bounded by great circles, so it lies within one hemisphere. The error appears when a weight exceeds the share of the area that the best hemisphere holds: 50 % with `bbox`. Weights below that converge, down to three regions. This is not a defect of the solver, so the combination cannot be made to work and raises, as decided.
- Longitudes beyond ±180 are wrapped with the polygon conversion of `to_lonlat` (new `wrap_longitudes`); input within ±180 is unchanged.

Not changed: the latitude model, and the stalls of the exact area solve for some inputs. Converting latitudes to the authalic sphere improves `bbox` runs (mean error on the earth 0.44 % to 0.22 %) but made union runs on islands worse by chance, because the exact solve stalls for some inputs (3 of 16 subsets of the most populous countries). Both are in #304.

## Figures

![input](input.png)

Top row: the ten most populous countries with longitudes from 0 to 360, cells clipped to the union of the countries.
Bottom row: three continents weighted by population, with cells over the whole earth; Asia holds 69 % of the weight.
