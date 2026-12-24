---
title: "Sphere symbol and tile layouts without the flat equal-area view (D-51)"
description: What changes when areas, neighbors, coasts, land cover and outline samples are measured on the sphere, and two bugs on main that the comparison found
kind: pr
pr: 446
url: https://github.com/bright-fakl/carto-flow/pull/446
topic: flow
project: carto-flow
branch: feat/sphere-symbols-without-plane
base: feat/map-model-symbols-tiles
date: 2026-12-24
related: map-model-plan, map-model-step6-pr
before: sphere symbol and tile layouts measure areas, neighbors, coasts and land cover in a flat equal-area view
after: they are measured on the sphere, from the internal map
inputs: bundled world countries and US states, boxes around the north pole and across longitude 180, 14 points
---

## Short answer

- The flat view can be removed from the calculations. Results near the pole and across longitude 180 stay the same when the input edges have close vertices; elsewhere the differences are small or in favor of the new code.
- The code does not get smaller. `src` is +571 / -320 lines; lines of code in the changed files go from 2892 to 3077, because geometry that shapely did in the plane is now in one new module. What goes away are the round trips between the plane and longitude/latitude and the shifted copies for longitude 180.
- The comparison found **two bugs on main** in the sphere tile layout. Both are unreleased and can be fixed in a few lines without this change.

"Today" below is the code of [PR 440](https://github.com/bright-fakl/carto-flow/pull/440). "Today with the two bug fixes" is the same code with only those fixes, which separates the effect of the fixes from the effect of removing the flat view.

## Two bugs on main

**1. Regions of several polygons have no outline** (from #370). `shapely.get_rings` returns nothing for a MultiPolygon, 26 of the 49 US states here. The tile layout then takes Maine, Florida and California for inland and Vermont for all coast. Coasts, nearby regions, islands and tile order are affected.

![coast share](coast_us.png)

**2. The pre-morph on the globe is flat** (from #386). `TileLayout(pre_morph=True)` with `projection="sphere"` never passes `sphere=True`, so the flow cartogram runs in the equal-area plane although the changelog says it runs on the sphere. This also means that the sphere pre-morph change in PR 440 was not reached by the layout; its description is corrected.

## What differs, and whether it is better

| difference | judgment |
|---|---|
| Canada and Greenland are no longer neighbors | better: they are 32 km apart, the tolerance is 10 km; the flat view shrinks north-south distances there |
| W. Sahara and Algeria, Russia and North Korea are now neighbors | better, though close to the limit: they share borders of 29 and 23 km |
| border lengths between neighbors (they weight the tile assignment) | better: 90 % of US borders over 100 km are within 1.01 to 1.15 of the true shared length, against 0.79 to 1.40 |
| neighbors of point-input cells (tile layout) | better: all 36 exact Voronoi neighbors, against 33 with lengths off by up to 10 times |
| coarse boxes around a pole lose 6 neighbor pairs | consistent with how edges are read (below), but possibly not what was meant |
| middle of the south polar cap | better: exactly the pole, today 33 km off |
| middle of Russia moves 40 km | change only: for a region this large neither projection center is more correct |
| world packing: symbols move by 93 km (median) | change only, caused by the three neighbor pairs; packing moves 62 km (median) when all latitudes are scaled by 0.99999 |
| world centroid: symbols move by 4 km (median) | change only |
| tiles: regions get other tiles (table) | mostly change. World with tile counts is 96 % as today with the fixes. One tile per region on the world differs as much as under the 0.99999 scaling. US with pre-morph and point input differ by more than round-off, from the corrected border lengths |
| land holes of world tiles: today 4, with fixes 0, new 3 | change only: land cover per tile and land masses are identical, the arrangement differs |
| distance from a region to its tiles, real neighbors with touching tiles (world, one tile per region) | with fixes: median 974 km, 230 of 313; new: 914 km, 239 of 313 |
| the same, US with pre-morph | with fixes: median 592 km, 92 of 107; new: 592 km, 94 of 107 |

### Neighbors

![neighbors on the world](neighbors_world.png)

![neighbors at the pole](neighbors_pole.png)

Both today's code and the new code read a longitude/latitude edge longer than 1 degree as the shortest path between its ends. With corners only, two rows of boxes with different widths do not meet along their parallel. Today the flat view still joins them near the pole. The new code does not. With vertices every degree, both give the same neighbors. This belongs to the question of how straight lines are read.

## Measures

| case | symbol positions, median / max km | neighbor pairs today / new (differ) | tiles with the same region: against today / against today with fixes | seconds today / new |
|---|---|---|---|---|
| us tiles_premorph | - | 107 / 107 (0) | 27 of 49 / 32 of 49 | 6.0 / 6.9 |
| points packing | 0.0 / 0 | 21 / 21 (0) | - | 1.3 / 1.2 |
| points tiles | - | 21 / 21 (0) | 11 of 14 / 11 of 14 | 0.5 / 0.5 |
| points tiles_cell | - | 21 / 21 (0) | 11 of 14 / 11 of 14 | 0.4 / 0.4 |
| points tiles_disk | - | 21 / 21 (0) | 6 of 14 / 6 of 14 | 0.5 / 0.4 |
| world packing | 93.0 / 2444 | 310 / 311 (3) | - | 7.3 / 4.3 |
| world centroid | 4.0 / 45 | 310 / 311 (3) | - | 7.4 / 5.5 |
| world tiles | - | 310 / 311 (3) | 86 of 177 / 97 of 177 | 7.4 / 5.6 |
| world tiles_count | - | between tiles: 13263 / 13270 (11) | 221 of 435 / 416 of 435 | 12.5 / 4.6 |
| polar packing | 0.3 / 461 | 20 / 20 (0) | - | 0.6 / 0.3 |
| polar centroid | 0.1 / 33 | 20 / 20 (0) | - | 0.8 / 0.4 |
| polar tiles | - | 20 / 20 (0) | 13 of 13 / 13 of 13 | 0.7 / 0.6 |
| polar tiles_count | - | between tiles: 123 / 123 (0) | 28 of 28 / 28 of 28 | 1.1 / 0.6 |
| across_180 packing | 0.0 / 0 | 17 / 17 (0) | - | 0.6 / 0.5 |
| across_180 centroid | 0.0 / 0 | 17 / 17 (0) | - | 0.5 / 0.5 |
| across_180 tiles | - | 17 / 17 (0) | 12 of 12 / 12 of 12 | 0.9 / 0.6 |
| across_180 tiles_count | - | between tiles: 87 / 87 (0) | 24 of 24 / 24 of 24 | 1.8 / 1.1 |

Peak memory of the whole comparison script: today 642 MB, today with the MultiPolygon fix 1360 MB, new 437 MB. Times are single runs on a busy machine.

## Figures

Each shows the input outline, then the results.

### World

![world_packing](world_packing.png)

![world_centroid](world_centroid.png)

![world_tiles](world_tiles.png)

![world_tiles_count](world_tiles_count.png)

### Around the north pole

![polar_packing](polar_packing.png)

![polar_centroid](polar_centroid.png)

![polar_tiles](polar_tiles.png)

![polar_tiles_count](polar_tiles_count.png)

### Across longitude 180

![across_180_packing](across_180_packing.png)

![across_180_centroid](across_180_centroid.png)

![across_180_tiles](across_180_tiles.png)

![across_180_tiles_count](across_180_tiles_count.png)

### US with pre-morph, and point input

![us_tiles_premorph](us_tiles_premorph.png)

![points_tiles](points_tiles.png)

## What stays on the plane

- Stored positions of sphere results (`layout_result.transforms` and its `crs`): a saved-result format, not a calculation.
- The area of a point-input boundary. Its edges are straight in longitude and latitude, for which the cylindrical formula is exact.
- The flow cartogram of the pre-morph computes on its own internal representation.

## Consequences for step 8

The symbol package no longer uses `to_plane`, `plane_to_lonlat` or the points added to plane pieces in `geo_utils/plane.py`. It still uses `lonlat_to_plane` and `plane_crs`. Flow, Voronoi and compaction still use the rest, so this alone deletes nothing there.

## Limits

- Land masses now join regions with a vertex on an edge of another (within 1 m). Regions that overlap without that are no longer joined; none of the test inputs has such a case.
- Point input with 14 equal symbols on the whole earth has no stable arrangement, today as well: moving the points by 0.1 mm moves symbols by thousands of km. The point cases here are sized by value.
- US states with tile counts and pre-morph on the sphere stop with "too many tiles" both today and new.

Scripts: `run.py` (results, run once per version of the code), `table.py`, `figures.py`, `coastfig.py`.
