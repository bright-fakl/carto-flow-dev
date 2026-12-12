---
title: "projection= on the symbol functions"
description: Symbol cartograms follow the same projection argument. Judge the look of sphere symbols drawn in Equal Earth.
kind: pr
pr: 269
url: https://github.com/bright-fakl/carto-flow/pull/269
issue: 89
topic: symbol
project: carto-flow
branch: feat/projection-symbols
base: main
date: 2026-12-12 05:40
before: projection=None
after: feat/projection-symbols with main of 2026-12-12 merged, default projection="auto"
related: projection-argument-pr, projection-plots-pr, sphere-packing-mode-pr
inputs: Natural Earth world countries; Europe without Russia and France.
---

## Figures

figure: fig_symbols.png — Left as given, right the default.

## What to judge

- Symbols placed on the sphere and drawn in Equal Earth (bottom right) keep their areas but not their shapes; the stretching is strong at high latitudes. The alternative is a view that keeps shapes but not areas, which plot(projection=...) allows.

## Behavior

- "auto" is the new default of create_symbol_cartogram and create_layout. Tiles, flow density, squares, pre_scale and save_history with the centroid layout fall back to Equal Earth with a warning for data of the whole earth; with "sphere" they raise.
- compactness and expansion work on the sphere. Where the symbols have no mean direction, or for expansion do not lie within a hemisphere, the layout warns that the option has no effect.
- Results are in the CRS of the input; this changes the behavior of PR 266 for projected input.
- Symbols start at the centroid of their region, as merged in PR 266.
- Merge order: PRs 267, 268, then this one.

## Needs a decision

- The Equal Earth fallback can place symbols outside the outline of the map, and then to_geodataframe and to_geojson raise a ValueError. create_symbol_cartogram(world, "pop_est", layout="tiles") on longitude and latitude data does so for 9 rows. The same holds for the flow cartogram (PR 267). Data already in an equal-area projection is not affected.
- With the default "auto", world data with the packing layout warns "expansion has no effect, because the symbols do not lie within a hemisphere", although no expansion was given: its default is 1. This is the behavior of PR 266 for projection="sphere", which "auto" now reaches by default.
