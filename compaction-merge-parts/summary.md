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

**Target value zero.** Maps with zero targets are sensitive: small changes of the mesh decide between a correct result, a few percent of area error, and a `ZeroDivisionError`. This holds on `main` too (issue 547; `main` leaves 0.97 % with Michigan, Hawaii and Maine zero). US states, 4 sets of zero states, 5 option sets; cases that are not listed are correct in both:

| zero states | options | before this fix (5c485d8) | now |
|---|---|---|---|
| Michigan, Hawaii, Maine | `merge_parts` | correct | 4 regions up to 1.4 % off |
| Michigan, Hawaii, Maine | `min_part_area=0.001` | `ZeroDivisionError` | correct |
| Michigan, Hawaii, Maine | both | correct | `ZeroDivisionError` |
| Michigan | none | correct | 1 region 1.4 % off |
| Michigan | `min_part_area=0.001` | 16 regions up to 5.3 % off | correct |
| Rhode Island, Massachusetts, New York, Washington | none | correct | 5 regions up to 5.5 % off |
| Rhode Island, Massachusetts, New York, Washington | `min_part_area=0.001` | correct | 1 region 2 % off |
| Rhode Island, Massachusetts, New York, Washington | both | 22 regions up to 47 % off | correct |
| Rhode Island, Massachusetts, New York, Washington | `"100 km2"` | correct | 3 regions up to 1.9 % off |

The vertex rule does not apply to regions with target zero: with it, one case ran 200 s instead of 20 s and left 8 regions up to 5.4 % off.
