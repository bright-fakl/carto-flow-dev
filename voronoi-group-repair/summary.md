---
title: "Voronoi: groups kept whole, and group_by acts by itself"
description: Issue 536 and PR 537; cause and fix of the group repair, numbers and figures before and after, and what stays unsolved.
kind: pr
pr: 537
url: https://github.com/bright-fakl/carto-flow/pull/537
issue: 536
topic: voronoi
project: carto-flow
date: 2026-12-29
---
Issue [536](https://github.com/bright-fakl/carto-flow/issues/536), PR [537](https://github.com/bright-fakl/carto-flow/pull/537).

## Cause

- The repair after the run exchanged cells of weighted maps without regard to their sizes, and kept reporting the old
  area error.
- The check that should keep the neighbor and direction steps from splitting a group took group numbers by district and
  adjacency by cell position. The two agree only before the first swap.
- The group step moved strays along paths that other groups had to survive, and left some districts stray.
- The repair during the run took most of the run time and each repair that moved cells undid the settling.
- `group_by` alone did nothing.

## Fix

- One group repair, shared with the symbol tile layout: pair swaps, then chains through up to three other groups. The
  regions of a group whose cells changed are then matched to the cells by their relative positions. The symbol tile
  layout gives identical results on 12 inputs.
- The neighbor and direction steps track the group of each cell, and swap only if no group ends up in more pieces.
- The repair runs once, after the run. It refuses weighted maps.
- `group_by` turns the repair on with equal areas (groups, then directions) and the group spring (0.5) with weights.
- A group counts as split further than its input if it has more pieces, or a piece beside the largest is bigger than the
  input piece of the same rank. A count of pieces alone would let an island of the input excuse a large stray block.

## Numbers

Split groups / stray cells / neighbors lost / wrong directions. "Before" is `group_by` alone on main, "old repair" is
main followed by `repair_topology()`. Times are on 2 threads.

Equal areas:

| input | before | old repair | after | time after (before, old repair) |
|---|---|---|---|---|
| states by region | 0 / 0 / 31 % / 1 | 0 / 0 / 31 % / 1 | 0 / 0 / 29 % / 0 | 0.9 s |
| districts by state | 13 / 36 / 47 % / 12 | 1 / 12 / 50 % / 40 | 0 / 0 / 47 % / 7 | 3.0 s (1.6 s, 7.7 s) |
| districts by state, premorph | 3 / 6 / 40 % / 16 | 0 / 0 / 43 % / 26 | 0 / 0 / 43 % / 5 | 2.9 s (1.3 s, 3.0 s) |
| countries by continent | 1 / 14 / 52 % / 11 | 1 / 14 / 52 % / 11 | 1 / 10 / 49 % / 2 | 0.8 s (0.5 s, 0.8 s) |
| countries by continent, premorph | 0 / 0 / 34 % / 7 | 0 / 0 / 34 % / 7 | 0 / 0 / 34 % / 1 | 0.6 s |
| states, one group on two coasts | 0 / 0 / 31 % / 1 | 0 / 0 / 63 % / 5 | 0 / 0 / 29 % / 0 | 0.7 s |

Weighted by population (largest area error stays below 1 % before and after; the old repair raised it to 31 % on
districts, 980 % on states and above 1000 % elsewhere):

| input | before | old repair | after (spring 0.5) |
|---|---|---|---|
| states by region | 1 / 1 / 48 % / 9 | 0 / 0 / 44 % / 9 | 0 / 0 / 39 % / 4 |
| districts by state | 15 / 42 / 47 % / 23 | 1 / 11 / 52 % / 54 | 3 / 15 / 42 % / 80 |
| districts by state, premorph | 4 / 7 / 40 % / 18 | 0 / 0 / 42 % / 30 | 1 / 4 / 38 % / 14 |
| countries by continent | 3 / 26 / 67 % / 20 | 1 / 28 / 71 % / 26 | 4 / 27 / 62 % / 21 |
| countries by continent, premorph | 1 / 1 / 32 % / 5 | 0 / 0 / 33 % / 9 | 1 / 1 / 27 % / 4 |
| states, one group on two coasts | 1 / 2 / 48 % / 9 | 0 / 0 / 52 % / 9 | 1 / 1 / 41 % / 3 |

## Figures

Stray cells are outlined in black. The second row zooms in where cells were stray.

Districts by state, equal areas:

![Districts by state, equal areas](districts-equal.png)

With premorph:

![Districts by state, equal areas, premorph](districts-equal-premorph.png)

States by region, equal areas:

![States by region, equal areas](states-equal.png)

Countries by continent, equal areas (the remaining split is explained below):

![Countries by continent, equal areas](world-equal.png)

A group that is in two pieces in the input, equal areas:

![States with a group on two coasts](split-input-equal.png)

Districts by state, weighted:

![Districts by state, weighted](districts-weighted.png)

With premorph:

![Districts by state, weighted, premorph](districts-weighted-premorph.png)

States by region, weighted:

![States by region, weighted](states-weighted.png)

Countries by continent, weighted:

![Countries by continent, weighted](world-weighted.png)

## Unsolved

- **World map with equal areas.** Africa stays split, with a block of cells in South America, and a warning names it.
  The Americas are a separate part of the outline and hold more cells than they have countries, so cells of other
  continents must lie there. No exchange of neighbors can join them. `premorph` sizes each landmass by its countries
  and the run then has no stray cells.
- **Weighted maps keep stray cells.** The spring is a pull, not a guarantee.
- **Directions on weighted districts get worse with the spring**: 80 reversed pairs, 23 without it. Spring strengths
  0.2 to 0.75 give 62 to 81.
- **The spring can stall a run.** Countries by continent (with and without premorph) and districts with premorph end as
  `"stalled"`, with areas within 1 %, and warn. Without the spring these runs settle.
- **Groups scattered over the input map are joined at a high cost.** States grouped by the 2020 presidential winner:
  joining 3 stray states raises lost neighbors from 31 % to 53 % (17 % to 50 % with premorph).
- **Large maps.** On a grid of 3136 cells in 49 groups started from shuffled positions, the repair takes 15 s and leaves
  6 groups split (18 of 42 stray cells). The stray pieces there have several cells, and a chain moves one cell at a time.
