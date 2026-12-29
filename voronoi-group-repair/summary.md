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
- The group step moved strays along paths that other groups had to survive, and left some districts stray. A chain moves
  one cell at a time, so no single move could reduce the pieces where a stray piece had several cells.
- The repair during the run took most of the run time and each repair that moved cells undid the settling.
- `group_by` alone did nothing.
- With the group spring, a point could alternate between two spots: the spring pulled it one way and the relaxation
  back, and the run ended as `"stalled"`.

## Fix

- One group repair, shared with the symbol tile layout: pair swaps, then chains through up to three other groups. In the
  Voronoi repair, when no chain lowers the number of pieces, one that shrinks a stray piece is applied. The symbol tile
  layout gives identical results on 12 inputs.
- The steps run in the order groups, compactness, neighbors (off by default with `group_by`), directions. None of the
  last three may leave a group in more pieces, or with more cells outside its largest piece.
- The repair runs once, after the run. It refuses weighted maps.
- `group_by` turns the repair on with equal areas and the group spring (0.5) with weights.
- A point whose move reverses the previous one eight times in a row halves its step at each further reversal, and
  doubles it again after eight moves in a row that do not reverse.
- A group counts as split further than its input if it has more pieces, or a piece beside the largest is bigger than the
  input piece of the same rank.

## US counties (3108 cells, 49 states)

Split states / stray cells / neighbors lost / wrong directions, and run time on 2 threads. "Before" is `group_by` alone
on main, "old repair" is main followed by `repair_topology()`.

| case | before | old repair | after |
|---|---|---|---|
| equal areas | 11 / 90 / 28 % / 49, 30 s | 2 / 30 / 36 % / 161, 54 s | 0 / 0 / 39 % / 19, 33 s |
| equal areas, premorph | 7 / 11 / 18 % / 21, 6 s | 0 / 0 / 25 % / 83, 22 s | 0 / 0 / 34 % / 24, 10 s |
| population | 42 / 243 / 62 % / 501, 35 s | 11 / 93 / 66 % / 567, 121 s | 19 / 90 / 60 % / 733, 61 s |
| population, premorph | 21 / 59 / 46 % / 180, 7 s | 1 / 1 / 52 % / 286, 27 s | 12 / 27 / 46 % / 169, 7 s |

The old repair on population weights breaks the areas (errors above 1000 %). Florida and New York stayed split with
equal areas in an earlier version of this PR: a limit of the search (stray pieces of 6 and 17 cells), not of the
outline, which is in one part. The group step took 70 s then; it takes about 12 s now.

Equal areas:

![Counties by state, equal areas](counties-equal.png)

With premorph:

![Counties by state, equal areas, premorph](counties-equal-premorph.png)

Weighted by population:

![Counties by state, weighted](counties-weighted.png)

## Numbers, other inputs

Split groups / stray cells / neighbors lost / wrong directions.

Equal areas:

| input | before | old repair | after | time after (before, old repair) |
|---|---|---|---|---|
| states by region | 0 / 0 / 31 % / 1 | 0 / 0 / 31 % / 1 | 0 / 0 / 29 % / 0 | 1.2 s |
| districts by state | 13 / 36 / 47 % / 12 | 1 / 12 / 50 % / 40 | 0 / 0 / 48 % / 6 | 3.3 s (1.6 s, 7.7 s) |
| districts by state, premorph | 3 / 6 / 40 % / 16 | 0 / 0 / 43 % / 26 | 0 / 0 / 43 % / 4 | 2.9 s (1.3 s, 3.0 s) |
| countries by continent | 1 / 14 / 52 % / 11 | 1 / 14 / 52 % / 11 | 0 / 0 / 51 % / 1 | 1.1 s (0.5 s, 0.8 s) |
| countries by continent, premorph | 0 / 0 / 34 % / 7 | 0 / 0 / 34 % / 7 | 0 / 0 / 34 % / 1 | 0.7 s |
| states, one group on two coasts | 0 / 0 / 31 % / 1 | 0 / 0 / 63 % / 5 | 0 / 0 / 40 % / 1 | 1.1 s |

Weighted by population (largest area error stays below 1 % before and after; the old repair raised it to 31 % on
districts, 980 % on states and above 1000 % elsewhere):

| input | before | old repair | after (spring 0.5) |
|---|---|---|---|
| states by region | 1 / 1 / 48 % / 9 | 0 / 0 / 44 % / 9 | 0 / 0 / 39 % / 4 |
| districts by state | 15 / 42 / 47 % / 23 | 1 / 11 / 52 % / 54 | 3 / 15 / 42 % / 80 |
| districts by state, premorph | 4 / 7 / 40 % / 18 | 0 / 0 / 42 % / 30 | 1 / 4 / 38 % / 14 |
| countries by continent | 3 / 26 / 67 % / 20 | 1 / 28 / 71 % / 26 | 3 / 25 / 60 % / 23 |
| countries by continent, premorph | 1 / 1 / 32 % / 5 | 0 / 0 / 33 % / 9 | 1 / 1 / 27 % / 4 |
| states, one group on two coasts | 1 / 2 / 48 % / 9 | 0 / 0 / 52 % / 9 | 1 / 1 / 41 % / 3 |

## Compactness step

Spread: for each group, the second moment of its cells about their center over that of a disc of the same area,
averaged over the cells. 1 is a disc. Each row compares the groups and directions steps without and with compactness.

| input | spread | neighbors lost | wrong directions |
|---|---|---|---|
| counties | 1.41 to 1.38 | 37.1 to 38.6 % | 19 to 19 |
| counties, premorph | 1.32 to 1.31 | 33.8 to 34.5 % | 24 to 24 |
| districts | 1.75 to 1.69 | 47.5 to 48.2 % | 7 to 6 |
| districts, premorph | 1.39 to 1.38 | 42.7 to 42.6 % | 5 to 4 |
| states, one group on two coasts | 3.55 to 2.23 | 29.4 to 40.4 % | 0 to 1 |
| states, one group on two coasts, premorph | 4.00 to 2.50 | 16.5 to 30.3 % | 0 to 2 |

States by region and countries by continent do not change. The step takes 1.2 s on counties and 0.5 s on districts.
Run after the direction step instead, it gave slightly more compact groups and many more wrong directions (56 instead of
19 on counties, 14 instead of 6 on districts), so it runs before.

![With and without compactness](compactness.png)

## Shorter steps for bouncing points

| run | before | after |
|---|---|---|
| districts by state, weighted, premorph | stalled, 400 iterations | settled, 64 |
| countries by continent (ESRI:54030), weighted, premorph | stalled, 400 | settled, 64 |
| countries by continent (EPSG:8857), weighted, premorph | stalled, 400 | settled, 74 |
| countries by continent, weighted | stalled, 500, largest area error 0.51 % | stalled, 700, 0.42 % |
| counties by state, weighted | stalled, 800, 0.04 % | stalled, 800, 0.76 % |

Without `group_by`, and in the settled runs with equal areas, no point moves (states, counties, elastic outline). Of the
settled weighted runs, districts move at most 0.04 cell widths, and on counties with premorph one point moves 0.2. The
last two runs in the table stall before and after, and end up to 4 cell widths apart. A rule that shortens the step at
every reversal also fixed the stalls, but moved points of settled maps by up to 2 cell widths, and was left out.

Points that moved more than a tenth of a cell width are outlined:

![Maps that change with shorter steps](step-shortening.png)

## Figures, other inputs

Stray cells are outlined in black. The second row zooms in where cells were stray.

Districts by state, equal areas:

![Districts by state, equal areas](districts-equal.png)

With premorph:

![Districts by state, equal areas, premorph](districts-equal-premorph.png)

States by region, equal areas:

![States by region, equal areas](states-equal.png)

Countries by continent, equal areas:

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

- **Weighted maps keep stray cells.** The spring is a pull, not a guarantee. On counties with population weights it ends
  with 19 states split, takes 61 s where the run without spring takes 37 s, and stalls.
- **Directions on weighted maps can get worse with the spring**: districts 23 without it and 80 with it, counties 501
  and 733.
- **Two weighted runs without premorph still stall**: countries by continent and counties.
- **Some groups cannot be joined.** A group cannot reach across a gap in the outline, and with equal areas a separate
  part of the outline can hold more cells than the regions that belong on it. `premorph` avoids the latter. The repair
  is also a search over short chains; on the inputs here it leaves no group split with equal areas.
- **Groups scattered over the input map are joined at a high cost.** States grouped by the 2020 presidential winner:
  joining 3 stray states raises lost neighbors from 31 % to 55 % (17 % to 50 % with premorph).
- **Compactness is bought with some neighbors**, most on the group that lies on two coasts.
