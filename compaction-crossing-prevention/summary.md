---
title: "Compaction: borders no longer pass over small islands"
description: Replaced borders keep every separate outline on its side; an alternative to the repair of PR 467
kind: pr
pr: 471
url: https://github.com/bright-fakl/carto-flow/pull/471
topic: infra
project: carto-flow
branch: fix/compaction-no-covering
base: main
date: 2026-12-25
related: map-model-step8-compaction-overlap-pr
before: a coast could cover a small island without crossing its edges
after: every replaced border keeps separate outlines and obstacles on their side
inputs: minimal cases, 60 added islands off the US coast, US states, counties and districts, world countries, plane and sphere
---

## Cause

The compaction keeps borders from crossing while it moves them. It also *replaces* borders: it divides them into equal
pieces (before the first descent and after each change of neighbors) and it changes neighbors. A replaced border can end
up on the other side of a whole feature without crossing any of its edges: a chord across the mouth of a bay passes over
an island in the bay. These places tested for crossings only, if at all.

- On the sphere a very small island that touches nothing is not meshed and not moved. It is an obstacle, and the first
  division of the coast jumps over it. This is the case of issue 468.
- The island of **another** region is covered in the same way, and then two rows of the result table overlap.
- In the plane a region's own small island is safe, because it is placed after the compaction. A small region of its
  own is meshed and can be covered.

## The fix

One rule wherever a border is replaced: every outline that is not connected to it, and every obstacle, stays on the side
it was on. The test is the winding number of the loop made of the old stretch and the new one around the points of the
other outlines.

- When a border is divided, a piece that would pass over such a point is split at the input vertex farthest from it,
  repeatedly. Only the pieces concerned get finer.
- A change of neighbors that would move a point to the other side is not made.

Nothing is repaired afterwards, and there is no case for islands or for the sphere. PR 467 is left open.

## The case of the issue

Zoomed on the bay. The middle panel is what is passed to a following step on main: the island lies inside the coast
(red). The result table of main hides it by uniting the two.

![The island in the bay, sphere](issue_example.png)

The island of another region, in the plane. On main the two rows of the result overlap.

![Another region's island, plane](other_region_plane.png)

## Islands off the US coast

60 islands of 1.6 km added in concave places off the coast, at the default and at `strength=1, coast_weight=0`, as parts
of the nearest state, as parts of a far state, or as rows of their own, in the plane and on the sphere (12 runs). Main
covers 36 islands in total, the branch 5, all of them where two connected borders cross (see "Not solved").

![An island off the coast, first example](island_off_coast_1.png)

![An island off the coast, second example](island_off_coast_2.png)

The island keeps only three vertices in both versions, and on the branch it can touch the coast. Neither is changed here.

## What else changes

| Map | Rows changed by more than 0.1 % | Median, maximum | Main with `strength` changed by 1e-6: median, maximum |
|---|---|---|---|
| US states, plane and sphere, default | none | | |
| US states, sphere, `strength=1` | none | | |
| World countries, sphere | none | | |
| Counties of Florida, Michigan, the northeast | none | | |
| US states, plane, `strength=1` | 49 of 49 | 2.6 %, 68 % | 9.9 %, 177 % |
| World countries, plane | 166 of 176 | 0.5 %, 8 % | 1.5 %, 22 % |
| Counties of Virginia | 121 of 133 | 0.4 %, 64 % | 0.4 %, 4 % |
| Congressional districts | 429 of 432 | 0.35 %, 22 % | 0.15 %, 11 % |

The changes are measured as the area of the symmetric difference relative to the region's area. The last column shows
how much main moves for a change of input that should not matter: one refined piece is enough to lead the compaction to
other changes of neighbors. In the counties of Virginia and the districts, single regions move more than that.

US states at `strength=1`:

![US states at strength 1](map_states_plane_strong.png)

World countries in the plane:

![World countries, plane](map_world_plane.png)

Counties of Virginia:

![Counties of Virginia](map_counties_va.png)

Congressional districts:

![Congressional districts](map_districts.png)

The districts had one visible overlap on main. It is gone, though this fix does not aim at it:

![An overlap of two districts](crossing_districts.png)

Run time is unchanged (US states 4.6 s and 4.5 s, on the sphere 3.5 s and 3.5 s, Virginia 7.8 s and 8.4 s).

## Not solved

**Two connected borders can still cross.** When borders are divided again after a change of neighbors, borders that
share an outline are not tested against each other. New Jersey and Delaware at `strength=1` cross on main and on the
branch; on the branch the overlap is larger. This is not the case of the issue, but it also leaves two regions overlapping.

![New Jersey and Delaware](crossing_states_plane_strong.png)

A version that also tests this (kept on the local branch `fix/compaction-resample-crossing`) removes the overlap of$
New Jersey and Delaware and leaves no island covered. It is not proposed: on the sphere world, the finer pieces leave two
coasts a fraction of a meter apart, the descent takes no step while they are there, and the Eurasia and Africa landmass
ends visibly less compact (mean roundness of all countries 0.64 instead of 0.71). The options are:

1. Merge this fix and open an issue for crossings between connected borders (recommended).
2. First make the descent cope with two borders that almost touch, then add the crossing test. This is the more
   complete route and the larger one.

**Drawing on the sphere.** A few rows of the sphere results (two of the world, one of the states) are invalid when their
edges are drawn straight in longitude and latitude, and valid with points every 5 km along the edges. Main has the same
rows, and a following Voronoi cartogram does not warn about them.

**An island that finds no free place** in the plane stays where the nearest vertex took it, as before.
