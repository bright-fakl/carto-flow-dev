---
title: "Compaction: borders no longer cross, and almost touching boundaries no longer stall"
description: Crossings are tested again after a change of neighbors, after a fix of the stall that the test had caused
kind: pr
pr: 480
url: https://github.com/bright-fakl/carto-flow/pull/480
issue: 475
topic: infra
project: carto-flow
branch: fix/compaction-connected-crossing
base: main
date: 2026-12-25 23:00
related: compaction-crossing-prevention
before: main @ 8c97444
after: fix/compaction-connected-crossing @ d103b9a
inputs: US states, counties and congressional districts, world countries, plane and sphere
---

## Cause of the overlap

When the borders are divided into equal pieces again after a change of neighbors, borders that share an outline were
not tested against each other. New Jersey and Delaware cross at `strength=1, coast_weight=0`.

## Cause of the stall

Adding the test alone had stalled the descent on the sphere world: mean roundness of the countries 0.64 instead of
0.71 (measured before PR 470 was merged). On the current main the same test no longer happens to produce the geometry
that stalls, so the mechanism was traced on the earlier base.

- A vertex is pinned if it is closer to another boundary than 1 % of its edges or of the spacing.
- A vertex with edges of about 1 m, 0.2 m from a coast on a map with a spacing of 40 km, is not pinned. Nothing in the
  smoothing metric couples it to that coast, so the descent direction moves the two relative to each other by far more
  than their distance.
- The line search damps only the vertices of the unsafe pairs. The damped step raises the energy, and the search gives
  up at a step of 1e-4 spacings (4 m), still much longer than the distance.

## Fix

1. A vertex closer than 1/1000 of the spacing (ten times the smallest step of the line search) to an edge is tied to
   both ends of the edge in the smoothing metric, with a weight that grows as 1/distance. The direction remains a
   descent direction and moves the two together. Pinning and the step test are unchanged.
2. The crossing test now also runs when the borders are divided again.

On the earlier base, with both, the mean roundness of the countries is 0.71.

## Figures

New Jersey and Delaware, `strength=1, coast_weight=0`, zoomed on the point where they meet Pennsylvania. Overlaps are
red. The result differs as a whole, so the coasts around the point are placed differently.

![New Jersey and Delaware](nj_de_overlap.png)

The stall on a minimal case: three regions with a shared border of 0.001 in a map 200 wide (the example of issue 460).
On main the descent stops almost at once; the branch result matches what main gives for longer borders.

![A very short border](short_border.png)

US states, `strength=1, coast_weight=0`:

![US states](map_states_plane_strong.png)

Congressional districts, same parameters:

![Congressional districts](map_districts_plane_strong.png)

World countries in the plane (identical):

![World countries](map_world_plane.png)

## Measures

| Map | Rows changed by more than 0.1 % | Median change | Overlapping pairs, main / branch | Mean roundness, main / branch | Run time, main / branch |
|---|---|---|---|---|---|
| US states, plane | 49 of 49 | 0.35 % | 0 / 0 | 0.733 / 0.735 | 10 s / 6 s |
| US states, plane, strength 1 | 49 of 49 | 17 % | 3 / 0 | 0.837 / 0.833 | 8 s / 9 s |
| US states, sphere | 17 of 51 | 0.05 % | 0 / 0 | 0.717 / 0.717 | 4 s / 4 s |
| US states, sphere, strength 1 | 49 of 51 | 1.4 % | 0 / 0 | 0.833 / 0.833 | 6 s / 5 s |
| US states after a flow cartogram | 49 of 49 | 2.6 % | 4 / 4 | 0.596 / 0.606 | 8 s / 10 s |
| World, plane | 0 of 176 | 0 | 0 / 0 | 0.731 / 0.731 | 31 s / 31 s |
| World, sphere | 22 of 176 | 0 | 0 / 0 | 0.715 / 0.714 | 42 s / 40 s |
| Counties of Florida, Michigan, the northeast | 0 | 0 | 0 / 0 | unchanged | 3 to 4 s |
| Counties of Florida, sphere | 0 of 67 | 0 | 0 / 0 | 0.752 / 0.752 | 7 s / 7 s |
| Counties of Virginia, plane | 92 of 133 | 0.13 % | 0 / 0 | 0.775 / 0.775 | 8 s / 9 s |
| Counties of Virginia, sphere | 100 of 133 | 0.15 % | 0 / 0 | 0.773 / 0.774 | 9 s / 9 s |
| Districts, plane | 424 of 432 | 0.3 % | 0 / 0 | 0.718 / 0.719 | 41 s / 43 s |
| Districts, sphere | 432 of 432 | 1.5 % | 0 / 0 | 0.726 / 0.723 | 69 s / 67 s |
| Districts, plane, strength 1 | 432 of 432 | 21 % | 1 / 3 | 0.829 / 0.825 | 84 s / 86 s |

The states after a flow cartogram overlap in the input. A change of `strength` by one part in a million moves main by a
median of 0.1 to 9 % of a region's area (states at strength 1: 4.6 %, districts at strength 1: 9 %), so single runs of
the strong cases are not comparable row by row.

Four runs with `strength` changed by parts in a million:

| | main | branch |
|---|---|---|
| States, strength 1, overlapping pairs | 3 in every run | 0 |
| Districts, strength 1, overlapping pairs | 1 to 7 | 2 to 3 |
| Districts, strength 1, overlapping area over map area | 0.8e-6 to 26e-6 | 0.55e-6 in every run |
| Districts, strength 1, mean roundness | 0.823 to 0.829 | 0.810 to 0.825 |

Area errors are as on main. No run is reported as blocked, and no descent ended on a collapsed step size in 15 surveyed
runs.

## What is not as good, and not solved

- **Districts at strength 1 are slightly less round** (mean over four runs 0.819 instead of 0.827). The crossing test
  alone did not show this in two runs (0.826 and 0.827); it comes with the ties.
- **The remaining overlap of the districts** is a small detached part placed onto a neighbor. No borders cross.
- **The very close pairs that are pinned** stay held in place, as before.
- **Issue 460** is only partly covered: its example no longer stalls, but a stall still gives no warning.

## Alternatives that were tried

| Variant | Outcome |
|---|---|
| Ties instead of pinning | parts that collapse reach contact, and areas are missed by up to 1.3 % |
| No pinning and no ties | the descent is blocked on the minimal cases and the sphere world stalls |
| Ties below 1/100 of the spacing instead of 1/1000 | districts at strength 1 less round (0.816) |
| Crossing test without ties | stalls on the earlier base |
