---
title: "Compaction: merging parts, removing small ones, meshing above a floor"
description: compact_coverage meshes every detached part above a map-wide floor (breaking), merges parts of a region that touch and removes small detached parts; before and after figures and measurements.
kind: pr
pr: 545
url: https://github.com/bright-fakl/carto-flow/pull/545
topic: compaction
project: carto-flow
branch: feat/compaction-merge-parts
base: main
date: 2026-12-30
related: compaction-lost-land, compaction-coast-pull
---
In the figures, red is the input outline. "main" is the released behavior, "new, all options off" the pull request without any option.

## What changes

| | rule |
|---|---|
| **Floor** (no option, breaking, 3.0.0) | A detached part is meshed from `(release / 2)^2 * mean region area` on, one value for the whole map (0.0625 % of the mean area at the default). Before: from 1 % of its region. Smaller parts keep their shape. |
| **Vertices of small rings** (no option, fix) | A small ring keeps about 24 vertices also after an arm is cut or borders change. `main` loses them there too. |
| `merge_parts` | `True`, a number below 1, or `"10 km"`. Parts above the floor merge on the mesh; parts below it are absorbed by their land or bridged to each other. |
| `min_part_area` | `None`, a number below 1 (fraction of the region), or `"100 km2"`. Removes detached parts below it after merging and joining, once; never a region's largest part. No floor applies to it. |

A warning says when the meshed parts besides one per region outnumber the regions.

A region with a target value of zero now loses its detached parts below the floor only; before, all below 1 % of the region.

## Islands that came out as triangles

Off Massachusetts. The division of the borders into pieces kept about 24 vertices on a small ring only when the mesh was first built. After any cut or merge every border was divided at the common spacing again, and a small island dropped to 3 or 4 vertices and lost up to half of its area. The released version does the same; meshing more islands made it visible.

![Massachusetts islands](islands-ma.png)

| detached parts over 100 km2, contiguous US states, all off | main | 5c485d8 | now |
|---|---|---|---|
| number | 21 | 8 | 17 |
| with fewer than 8 vertices | 2 | 6 | 0 |
| median vertices | 28 | 4.5 | 24 |

## US maps

![US maps](maps-us.png)

## Canada, South America, Europe, world

![World maps](maps-world.png)

## Run time

| all options off, time (s), best of 2 or 3 runs | main | before this fix (5c485d8) | now |
|---|---|---|---|
| US states, contiguous | 6.2 | 8.2 | 9.5 |
| Florida counties | 6.4 | 7.2 | 8.0 |
| US states, sphere | 12.0 | 15.6 | 16.4 |

More vertices make each step dearer (16 % more vertices on average on the states) and add 2 rounds of changes (13 instead of 11). The test for crossing borders is about 10 times faster with the same output, which saves about 1 s on the states.

Not done, for you to decide:

| change | time, contiguous states (s) | cost |
|---|---|---|
| keep about 16 vertices instead of 24 | 8.2 instead of 9.5 (8 or 12 give the same time as 16) | coarser islands |
| end a step after 1 round that changes nothing instead of 2 | 8.4 instead of 9.5 | shapes move by up to 15 km, also where no island is involved (point spacing 20 km) |

## Measurements (strength 0.3)

Lost land is the root-mean-square distance from the input coast to the coast of the result, zero where land still covers it, in point spacings; a removed part counts as lost. Times are single runs and vary by about 1 s, more on the sphere.

| map (limit) | run | parts | lost land | max area error (%) | time (s) | peak memory (MB) |
|---|---|---|---|---|---|---|
| US states (100 km2) | main | 829 | 0.22 | 0.000 | 5.8 | 406 |
|  | all off | 829 | 0.22 | 0.000 | 9.4 | 410 |
|  | merge | 130 | 0.31 | 0.000 | 8.2 | 416 |
|  | removal | 76 | 0.45 | 0.000 | 9.0 | 415 |
|  | both | 78 | 0.37 | 0.000 | 9.1 | 432 |
| Florida counties (10 km2) | main | 193 | 0.30 | 0.000 | 6.0 | 425 |
|  | all off | 193 | 0.28 | 0.000 | 8.0 | 460 |
|  | merge | 144 | 0.32 | 0.000 | 10.8 | 432 |
|  | removal | 82 | 2.64 | 0.000 | 7.0 | 447 |
|  | both | 84 | 2.58 | 0.000 | 8.9 | 410 |
| Canada (1000 km2) | main | 30 | 0.42 | 0.000 | 0.6 | 352 |
|  | all off | 30 | 0.40 | 0.000 | 1.6 | 364 |
|  | merge | 5 | 0.57 | 0.000 | 1.0 | 354 |
|  | removal | 30 | 0.40 | 0.000 | 1.7 | 362 |
|  | both | 5 | 0.57 | 0.000 | 1.0 | 355 |
| South America (1000 km2) | main | 15 | 0.38 | 0.000 | 1.8 | 363 |
|  | all off | 15 | 0.37 | 0.000 | 1.7 | 363 |
|  | merge | 14 | 0.37 | 0.000 | 1.7 | 366 |
|  | removal | 15 | 0.37 | 0.000 | 1.7 | 362 |
|  | both | 14 | 0.37 | 0.000 | 1.6 | 364 |
| Europe (1000 km2) | main | 44 | 0.36 | 0.000 | 3.2 | 407 |
|  | all off | 44 | 0.36 | 0.000 | 3.2 | 391 |
|  | merge | 44 | 0.36 | 0.000 | 3.3 | 399 |
|  | removal | 44 | 0.36 | 0.000 | 3.2 | 399 |
|  | both | 44 | 0.36 | 0.000 | 3.2 | 399 |
| world, Equal Earth (1000 km2) | main | 289 | 0.81 | 0.000 | 47.4 | 467 |
|  | all off | 289 | 0.88 | 0.000 | 61.1 | 470 |
|  | merge | 240 | 0.93 | 0.000 | 62.3 | 508 |
|  | removal | 285 | 2.40 | 0.000 | 61.2 | 579 |
|  | both | 238 | 2.42 | 0.000 | 68.7 | 538 |
| US states, sphere (100 km2) | main | 828 | 0.18 | 0.004 | 10.8 | 455 |
|  | all off | 829 | 0.20 | 0.001 | 17.5 | 462 |
|  | merge | 174 | 0.29 | 0.001 | 9.6 | 424 |
|  | removal | 76 | 0.42 | 0.001 | 11.7 | 430 |
|  | both | 72 | 0.39 | 0.001 | 11.0 | 421 |
| world, sphere (1000 km2) | main | 287 | 0.77 | 0.029 | 37.7 | 519 |
|  | all off | 287 | 0.77 | 0.031 | 49.4 | 514 |
|  | merge | 251 | 0.98 | 0.008 | 49.9 | 493 |
|  | removal | 286 | 0.77 | 0.034 | 49.2 | 516 |
|  | both | 251 | 0.98 | 0.043 | 49.5 | 483 |

All runs are valid with no empty region.

## What to judge

- **All options off.** US states, Florida counties, South America and Europe look the same as `main` except for small islands, which are rounded (New England, Massachusetts). Canada changes most: its mid-sized Arctic islands become round.
- **Canada takes 1.6 s instead of 0.6 s** and warns (22 parts against 1 region). The warning rule fires on any map with more detached parts than regions, however cheap.
- **Runs are longer with all options off**, see the run time table; world maps by a quarter to a third.
- **Removal costs lost land**, most where the removed parts lie far from other land (Florida Keys, remote islands on the world map). The areas of the regions stay on target.

## Limitations found

**Parts just above the floor can fail to merge.** A merge on the mesh needs a neck as wide as a collapsed arm of the region, `release / 2 * sqrt(region area)`. The floor uses the mean region area. Synthetic case, one region much larger than the others (floor side 16, collapsed width 50), two squares 10 apart:

| side of the squares | 12 | 18 | 30 | 45 | 55 | 65 | 80 |
|---|---|---|---|---|---|---|---|
| parts of the region (3 = not merged) | 2 (bridged) | 3 | 3 | 3 | 2 | 2 | 2 |

With `merge_parts=True`, pairs of this kind are left apart on real maps too: one on US states, one on Florida counties, three in the world. No rule was added.

## Maps with target values of zero

### Compaction after a flow cartogram with zero values

Flow cartogram of the contiguous US states by population with the listed states at zero, `repair_polygons` on its result, then `compact_coverage`. "off" counts regions with a target that miss it by more than 0.1 %.

| zero states | `target_areas="value"`, main | pull request | default targets, main | pull request |
|---|---|---|---|---|
| MI | 0, 10 s | 0, 14 s | 0, 7 s | 0, 11 s |
| FL | 0, 13 s | 0, 18 s | 0, 9 s | 0, 12 s |
| RI, MA, NY, WA | 0, 21 s | 0, 48 s | 0, 24 s | 0, 34 s |
| MI, ME | 0, 10 s | 0, 14 s | 0, 8 s | 0, 10 s |
| CA, TX | 21 (1.4 %), 7 s | 0, 27 s | 0, 13 s | 0, 14 s |
| DE, MD, NJ | 0, 21 s | 0, 32 s | 0, 10 s | 0, 34 s |
| VT, NH, ME | 21 (0.97 %), 6 s | 0, 12 s | 0, 10 s | 0, 16 s |
| KS, NE, CO | 0, 12 s | 0, 12 s | 0, 8 s | 0, 14 s |
| MT | 0, 14 s | 0, 11 s | 0, 7 s | 0, 14 s |
| DC, RI, DE | 18 (0.75 %), 12 s | 0, 14 s | 0, 9 s | 0, 13 s |
| LA, FL | 0, 11 s | 0, 22 s | 0, 9 s | 0, 15 s |
| MI, VA, WA | 0, 42 s | 0, 35 s | 0, 19 s | 0, 37 s |

- No region is off with the pull request; `main` has regions off for three sets with `target_areas="value"`.
- **Run time**: for RI, MA, NY, WA, timed again on an idle machine, 41 s against 22 s on `main` with `target_areas="value"`, and 36 s against 27 s with default targets.
- **What broke it** (earlier commit of this pull request, e486702): rings of zero regions were again given extra vertices, and the area step failed more often. For RI, MA, NY, WA zero, the vertices on those rings grew from 1320 to 3168 over the run, the step gave up in most rounds and set the targets of other regions to the areas they had (up to 390 times their target), and 5 states ended up to 60 % off.
- **Fix**, two parts, no new constant or option: before the area step gives up, the regions with target zero are no longer asked to shrink, and the steps continue for the others; and the input outline of a region with target zero adds no vertices to the first mesh. Without the second part (commit 8789552), DE, MD, NJ had 5 regions off by 0.5 % and the four-state case took 63 s.
- **Robustness**: that case and the same states at zero on the input areas stay correct with the input scaled by 1 ± 1e-12, 1e-9, 1e-7 and 1 + 1e-5 (12 runs).
- With `merge_parts=True` (RI, MA, NY, WA): default targets no region off, after a crash (`GEOSException`) was fixed; `target_areas="value"` 1 region off by 0.63 %. With `min_part_area="100 km2"`: no region off in both. `main` has neither option.
- After a Voronoi cartogram (`weights="value"`), 12 sets, both target choices: no region off on `main` or here. The zero regions come out as empty geometries, which are reported as invalid on both.
- **The flow result itself is invalid geometry** before repair, with no compaction involved: for RI, MA, NY, WA zero the polygons of New York, Massachusetts and Rhode Island (zero) and of Connecticut, New Jersey and Vermont are not valid. After repair the polygons are valid but do not form a coverage (they overlap). Not changed here.

### Full-size states at zero

Targets equal to the input areas, EPSG:5070, all options off. Maps like these stay a known limitation under #547.

| zero states | main: regions off (max), time | pull request |
|---|---|---|
| Michigan | 0, 25 s | 0, 83 s |
| Florida | 0, 18 s | 0, 22 s |
| RI, MA, NY, WA | 0, 37 s | 0, 31 s |
| Michigan, Maine | 5 (0.97 %), 62 s | 0, 46 s |
| California, Texas | 0, 73 s | 0, 76 s |
| DE, MD, NJ | 0, 27 s | 0, 25 s |
| VT, NH, ME | 0, 40 s | 0, 51 s |
| KS, NE, CO | 45 (34 %), 242 s | 0, 19 s |
| Montana | 0, 21 s | 0, 18 s |
| DC, RI, DE | 0, 8 s | 0, 12 s |
| Louisiana, Florida | 2 (0.28 %), 43 s | 0, 31 s |
| Michigan, Virginia, Washington | 0, 39 s | 8 (0.67 %), 53 s |

In ESRI:102008, RI, MA, NY, WA (40 s) and Michigan, Virginia, Washington have no region off either, but the second takes 391 s (`main`: 19 and 60 s; 51 s at commit 8789552). These changes leave maps without zero values identical (states, Florida counties, Canada, South America, Europe, world, states on the sphere; options off and merging). Small changes of the input or of the method can still move an area of these maps by much: variants tried on the way to this fix each failed on one of the cases above.

**#547 script** (population targets, far from the input areas): not run on the final code. At commit 8789552 neither Michigan, Hawaii, Maine nor Michigan alone finished in 600 s (before that commit, Michigan alone returned after 294 s with 30 regions more than 1 % off). `main`: Michigan, Hawaii, Maine raises `ZeroDivisionError` after 61 s, Michigan alone does not finish in 600 s. #547 stays open.

### Cutting limits and stringiness

The release length of a border and the width and reach of a cut grow with the square root of the target area, so around a zero region they are a few meters and its threads are not cut. A fix that used the mean target for these lengths was tried and reverted (72dc80e, 5c89075): it made a tested case miss an area by 46 % on CI. Cuts of such threads are also refused because the result crosses itself. Perimeter squared over area was measured as a replacement for the width test and does not support it (details in the report).

**Why threads survive even with longer lengths** (state at the end of the four-state run): the large remainders are about 0.5 km wide on average, far below the width of 10 km, and one arm per ring is found. Every cut of it is refused:

- New York, Massachusetts and Rhode Island: the polygons after the cut cross themselves. The chord joins vertices of the two walls about 20 km apart along the thread, and the thread is bent at that scale.
- Washington: the cut raises the energy (the coast terms hold the thread), or, at the longest length, gives invalid polygons.
- Remainders of less than 1 km2 are thinner still; most are not reported as arms at all.

Cutting to equal length on both walls and retrying at half the length (also after an energy rise) reduced the remainders from about 910 km2 to 610 km2 in that case, but moved borders by up to 44 km on maps without zero values, so it was not kept.

### Perimeter squared over area as a measure of stringiness (measured only)

P²/A is 13 for a circle and 16 for a square. It depends on the detail of the outline, so it is given for the outline as is and simplified to half the mesh spacing (about 10 km). Mean width is 2A/P.

| piece | P²/A | simplified | mean width, km |
|---|---|---|---|
| Chile | 134 | 133 | 150 |
| Vietnam | 74 | 73 | 135 |
| Norway | 67 | 67 | 140 |
| Oklahoma panhandle | 79 | 78 | 28 |
| Cape Cod | 103 | 54 | 8 |
| Florida | 76 | 54 | 89 |
| Delmarva | 94 | 44 | 17 |
| Gambia | 36 | 37 | 40 |
| Florida panhandle | 43 | 32 | 56 |
| Idaho panhandle | 30 | 25 | 80 |
| Delaware, New Jersey, Vermont, Rhode Island, Tennessee | 29 to 37 | 24 to 30 | 17 to 109 |

Pieces cut off with the reverted limits change, and what was left (P²/A as is):

| set | pieces | quartiles of P²/A (min, 25 %, median, 75 %, max) | median width, km |
|---|---|---|---|
| cut, map without zeros | 9 | 21, 25, 29, 77, 134 | 2.8 |
| cut, zero regions (four states / Michigan, Virginia, Washington) | 76 / 105 | 29, 327, 1514, 6959, 68770 / 35, 564, 2606, 3630, 200402 | 0.04 / 0.05 |
| cut, other regions of those maps | 47 / 51 | 24, 66, 183, 591, 13124 / 26, 47, 115, 452, 7577 | 0.45 / 0.79 |
| left of zero regions | 12 / 12 | 342, 2239, 5198, 7846, 110171 / 1374, 5037, 7072, 11096, 33557 | 0.02 / 0.01 |

- **Separation.** The remainders of zero regions (342 and up) are well apart from natural thin land (at most 134). The pieces that are cut are not: a quarter of the pieces cut in zero regions, and most cut on maps without zeros, lie in the range of natural land. P²/A of a short compact stub is low even when it has to go.
- **Width.** Mean width separates the remainders (under 0.1 km) from natural land (8 km and more) at least as well, and has a length the mesh can be compared with.
- **Location.** P²/A is a number for a whole piece. To say where to cut, one would have to split the outline into candidate pieces (every chord across the part) and rank them, which is more work than the width test, which marks the pinched vertices directly.
- **Constant.** A threshold somewhere between about 150 and 340 would be a new tuned number, and it would depend on the detail of the input outline.

So P²/A does not replace the width test. It could at most report that a finished region is stringy.
