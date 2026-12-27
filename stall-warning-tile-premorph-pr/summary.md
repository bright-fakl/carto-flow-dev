---
title: "Stall warning names grid=auto; tile pre-morph runs to its targets"
description: The default tile pre-morph stopped at 100 iterations, far from the tile counts on several inputs; it now uses the flow cartogram defaults. Warnings for stalled flat-map morphs name grid="auto".
kind: pr
pr: 525
url: https://github.com/bright-fakl/carto-flow/pull/525
topic: flow, symbol
project: carto-flow
date: 2026-12-27
related: exploration-default-grid
---
PR [525](https://github.com/bright-fakl/carto-flow/pull/525).

## Warnings

The default stays `grid=256`. The stall warning now names `MorphOptions(grid="auto")`, and so does the small-target warning when no grid up to 2048 cells resolves the regions. Neither does so on the sphere, for a ladder of grids, or from a grid of 2048 cells.

Regions off by more than 20 %, flat maps:

| input | 256 | then `workflow.morph(grid="auto")` | `grid="auto"` from the start |
|---|---|---|---|
| US counties, population | 1718 | 127 | 535 |
| US counties, Black population | 2110 | 1286 | 1701 |
| districts, Black population | 13 | 3 | 0 |
| districts, Hispanic population | 7 | 2 | 0 |
| world, GDP | 51 | 20 | 22 |
| world, population | 10 | 4 | 6 |
| Texas counties, population | 28 | 8 | 6 |

`grid="auto"` does not solve the hard cases completely, and it can leave more invalid polygons: US counties by population have 70 at 256 and 176 with `"auto"`.

## Tile pre-morph

**Cause.** `TileLayout(pre_morph=True)` without `morph_options` used `MorphOptions(n_iter=100)`. The limit ended runs that were still improving. The grid is not the cause: `grid="auto"` with 100 iterations fails on the same Texas input.

**Fix.** The default is `MorphOptions()`, 500 iterations. A run that converges or stalls within 100 iterations is unchanged.

figure: premorph.png — Input, pre-morph before and after. Color is the area error against the tile count.

figure: tiles.png — Input and tile layouts before and after. A region keeps its color across the panels.

Pre-morph area error, mean / max in percent, and neighbor pairs that stay in contact in the layout (hexagons):

| input | 100 (before) | 500 (after) | "auto", 100 | contacts kept, before / after |
|---|---|---|---|---|
| US states, House seats | 18.4 / 207 | 0.6 / 6 | 2.2 / 8 | 91 / 92 of 107 |
| Europe, population | 1.8 / 9 | 1.8 / 9 | 0.6 / 2 | 56 / 56 of 71 |
| South America, population | 1.9 / 7 | 1.9 / 7 | 2.1 / 5 | 21 / 21 of 23 |
| Africa, population | 1.2 / 9 | 1.2 / 9 | 2.0 / 9 | 81 / 81 of 110 |
| Washington counties, population | 114.0 / 567 | 1.5 / 8 | 3.9 / 11 | 53 / 51 of 79 |
| Arizona counties, population | 133.9 / 499 | 1.5 / 6 | 2.4 / 8 | 15 / 16 of 32 |
| Massachusetts counties, population | 1.4 / 8 | 1.4 / 8 | 1.4 / 7 | 17 / 17 of 19 |
| Maryland counties, population | 1.6 / 8 | 1.6 / 8 | 2.2 / 8 | 26 / 26 of 35 |
| California counties, population | 31.8 / 267 | 2.0 / 7 | 1.7 / 8 | 94 / 91 of 134 |
| Texas counties, population | 118.0 / 1007 | 2.3 / 9 | 118.2 / 1009 | 374 / 393 of 648 |
| districts grouped by state | 18.1 / 204 | 0.7 / 6 | 2.1 / 8 | 633 / 624 of 1121 |
| states grouped by division | 4.8 / 8 | 4.8 / 8 | 3.1 / 6 | 82 / 82 of 107 |
| US states, one tile each | 0.8 / 9 | 0.8 / 9 | 3.4 / 10 | 90 / 90 of 107 |
| Europe, one tile each | 2.3 / 8 | 2.3 / 8 | 4.0 / 9 | 55 / 55 of 71 |
| Texas counties, one tile each | 0.4 / 6 | 0.4 / 6 | 0.5 / 5 | 553 / 553 of 648 |
| Washington counties, one tile each | 1.6 / 9 | 1.6 / 9 | 1.0 / 8 | 64 / 64 of 79 |
| Ohio districts, one tile each | 3.3 / 10 | 3.3 / 10 | 1.7 / 5 | 27 / 27 of 35 |
| US districts, one tile each | 31.6 / 493 | 0.9 / 8 | 4.1 / 53 | 781 / 761 of 1121 |

Totals over the 18 inputs:

| | before | after |
|---|---|---|
| pre-morph regions off by more than 20 % | 545 | 0 |
| runs that reach the iteration limit | 7 | 0 |
| neighbor pairs kept (of 4547) | 3113 | 3100 |
| regions touching no true neighbor | 13 | 16 |
| enclosed empty tiles over land | 14 | 8 |
| invalid pre-morph polygons (made valid before use) | 7 | 21 |
| layout run time, all inputs | 42 s | 41 s |

Peak memory per run is unchanged within a few MB. The layouts are about as good by neighbor contacts and by the direction between neighbors; the gain is that the pre-morph reaches the areas it is meant to have. Without a pre-morph the same inputs keep 3025 pairs.

On the sphere the same limit applies: world by population, 800 tiles, goes from 36 % to 1.2 % mean error (148 iterations), Africa by population is unchanged.

## Not covered

A morph that runs all `n_iter` iterations without stalling, with no region below a grid cell, ends without a warning, however far from its targets it is.
