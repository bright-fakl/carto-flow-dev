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
| `merge_parts` | `True`, a number below 1, or `"10 km"`. Parts above the floor merge on the mesh; parts below it are absorbed by their land or bridged to each other. |
| `min_part_area` | `None`, a number below 1 (fraction of the region), or `"100 km2"`. Removes detached parts below it after merging and joining, once; never a region's largest part. No floor applies to it. |

A warning says when the meshed parts besides one per region outnumber the regions.

A region with a target value of zero now loses its detached parts below the floor only; before, all below 1 % of the region.

## US maps

![US maps](maps-us.png)

## Canada, South America, Europe, world

![World maps](maps-world.png)

## Measurements (strength 0.3)

Lost land is the root-mean-square distance from the input coast to the coast of the result, zero where land still covers it, in point spacings; a removed part counts as lost.

| map (limit) | run | parts | lost land | max area error (%) | time (s) | peak memory (MB) |
|---|---|---|---|---|---|---|
| US states (100 km2) | main | 829 | 0.22 | 0.000 | 6.3 | 467 |
|  | all off | 829 | 0.21 | 0.000 | 7.6 | 414 |
|  | merge | 131 | 0.31 | 0.000 | 6.4 | 401 |
|  | removal | 76 | 0.44 | 0.000 | 6.7 | 411 |
|  | both | 80 | 0.37 | 0.000 | 7.3 | 401 |
| Florida counties (10 km2) | main | 193 | 0.30 | 0.000 | 6.1 | 433 |
|  | all off | 193 | 0.28 | 0.000 | 6.4 | 439 |
|  | merge | 145 | 0.32 | 0.000 | 7.8 | 403 |
|  | removal | 82 | 2.63 | 0.000 | 6.3 | 442 |
|  | both | 84 | 2.57 | 0.000 | 7.4 | 425 |
| Canada (1000 km2) | main | 30 | 0.42 | 0.000 | 0.6 | 356 |
|  | all off | 30 | 0.40 | 0.000 | 1.8 | 364 |
|  | merge | 5 | 0.55 | 0.000 | 1.0 | 356 |
|  | removal | 30 | 0.40 | 0.000 | 1.8 | 364 |
|  | both | 5 | 0.55 | 0.000 | 1.0 | 353 |
| South America (1000 km2) | main | 15 | 0.38 | 0.000 | 1.8 | 362 |
|  | all off | 15 | 0.38 | 0.000 | 1.8 | 365 |
|  | merge | 14 | 0.37 | 0.000 | 1.7 | 366 |
|  | removal | 15 | 0.38 | 0.000 | 1.8 | 369 |
|  | both | 14 | 0.37 | 0.000 | 1.7 | 360 |
| Europe (1000 km2) | main | 44 | 0.36 | 0.000 | 3.2 | 390 |
|  | all off | 44 | 0.36 | 0.000 | 3.3 | 397 |
|  | merge | 44 | 0.36 | 0.000 | 3.4 | 405 |
|  | removal | 44 | 0.36 | 0.000 | 3.3 | 403 |
|  | both | 44 | 0.36 | 0.000 | 3.4 | 398 |
| world, Equal Earth (1000 km2) | main | 289 | 0.81 | 0.000 | 47.6 | 526 |
|  | all off | 289 | 0.88 | 0.000 | 56.9 | 555 |
|  | merge | 241 | 0.93 | 0.000 | 60.9 | 502 |
|  | removal | 285 | 2.40 | 0.000 | 57.8 | 535 |
|  | both | 239 | 2.42 | 0.000 | 70.8 | 479 |
| US states, sphere (100 km2) | main | 828 | 0.18 | 0.004 | 18.8 | 532 |
|  | all off | 828 | 0.18 | 0.004 | 16.1 | 468 |
|  | merge | 176 | 0.30 | 0.002 | 8.8 | 416 |
|  | removal | 76 | 0.41 | 0.002 | 11.5 | 426 |
|  | both | 73 | 0.39 | 0.002 | 9.5 | 399 |
| world, sphere (1000 km2) | main | 287 | 0.77 | 0.029 | 37.1 | 512 |
|  | all off | 287 | 0.77 | 0.029 | 47.6 | 513 |
|  | merge | 255 | 0.97 | 0.052 | 50.1 | 485 |
|  | removal | 286 | 0.77 | 0.028 | 53.2 | 513 |
|  | both | 254 | 0.97 | 0.042 | 50.8 | 479 |

All runs are valid with no empty region. US states have no region off its area with the new floor (largest error 3e-12 %).

## What to judge

- **All options off.** US states, Florida counties, South America and Europe look the same as `main` except for small islands, which are now rounded into coarse shapes (New England). Canada changes most: its mid-sized Arctic islands become round.
- **Canada takes 1.8 s instead of 0.6 s** and warns (22 parts against 1 region). The warning rule fires on any map with more detached parts than regions, however cheap.
- **World maps run longer with the floor**: 57 s against 48 s (Equal Earth), 48 s against 37 s (sphere). US states take 7.6 against 6.3 s; US states on the sphere are faster, 16 against 19 s.
- **Removal costs lost land**, most where the removed parts lie far from other land (Florida Keys, remote islands on the world map).

## Limitations found

**Parts just above the floor can fail to merge.** A merge on the mesh needs a neck as wide as a collapsed arm of the region, `release / 2 * sqrt(region area)`. The floor uses the mean region area. Synthetic case, one region much larger than the others (floor side 16, collapsed width 50), two squares 10 apart:

| side of the squares | 12 | 18 | 30 | 45 | 55 | 65 | 80 |
|---|---|---|---|---|---|---|---|
| parts of the region (3 = not merged) | 2 (bridged) | 3 | 3 | 3 | 2 | 2 | 2 |

On US states, Florida counties, Canada, South America, Europe and the world, no two meshed parts of a region within the contact distance were left apart at `merge_parts=True`. No rule was added.

**Stopped-early warning.** US states with `min_part_area="100 km2"` alone stops early at Texas. The result differs from the 200 km2 run by up to 21 km there (one point spacing is 20 km). 10, 50, 200 and 1000 km2 do not stop.

**Target value zero with `min_part_area`** (US states, several states set to zero):

| zero states | `min_part_area` | result |
|---|---|---|
| Michigan, Hawaii, Maine | 0.001 | `ZeroDivisionError` |
| Michigan | 0.001 | 16 regions up to 5 % off |
| Michigan, Hawaii, Maine; Michigan | `"100 km2"` | correct |
| Florida; Rhode Island, Massachusetts, New York, Washington | both | correct |

A meshed detached part of a zero region now exists from the floor on (before: from 1 %), and it can shrink to no area. Making zero regions drop all detached parts removed the crash but left 38 regions up to 25 % off with `merge_parts=True`, so it was not kept. Without `min_part_area`, zero targets gave correct areas.
