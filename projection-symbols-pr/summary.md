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
base: feat/sphere-mode-symbol-layouts
date: 2026-12-11 05:43
before: projection=None
after: feat/projection-symbols @ e93524e, default projection="auto"
related: projection-argument-pr, projection-plots-pr, sphere-packing-mode-pr
inputs: Natural Earth world countries; Europe without Russia and France.
---

## Figures

figure: fig_symbols.png — Left as given, right the default.

## What to judge

- Symbols placed on the sphere and drawn in Equal Earth (bottom right) keep their areas but not their shapes; the stretching is strong at high latitudes. The alternative is a view that keeps shapes but not areas, which plot(projection=...) allows.

## Behavior

- "auto" is the new default of create_symbol_cartogram and create_layout. Tiles, flow density, squares and pre_scale fall back to Equal Earth with a warning for data of the whole earth.
- Results are in the CRS of the input; this changes the behavior of PR 266 for projected input.
- Merge order: PRs 266, 267, 268, then this one.
