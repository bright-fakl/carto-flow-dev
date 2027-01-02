---
title: "Compaction: replacing the pinning of vertices"
description: A one-sided step test lets collapsed arms retract, but is not ready to merge. Zero-value maps run much longer and default results on Alaska are worse. Today's code leaves 17 edge crossings with population targets, which a check on changes of neighbors removes.
kind: exploration
topic: compaction
project: carto-flow
base: fix/compaction-zero-values
date: 2027-01-01
related: compaction-zero-values
status: on-hold
---
No pull request. "Today" is the branch of PR 548. Every run listed was checked for proper crossings between any ring
edges of all regions, for overlaps between regions and for invalid regions.

## What pinning does

A vertex closer to another boundary than 1 % of its shortest edge is not moved at all (since the first version of the
compaction). Crossings are prevented by the step test, not by the pinning. The pinning does two other things:

- It keeps contacts out of the step test, which otherwise refuses steps: without pinning the descent on Alaska stalls
  with no accepted step and gaps down to 3.5e-15 mesh spacings.
- It keeps walls apart, so that topology changes rarely produce crossings. This is not complete: see the last section.

## Variants

- (a) Today.
- (b) No pinning. Alaska at 1/80 of its area, no arm cutting, 30 runs, default parameters: outline 1790 km (today
  4247). It gets there with a stalled descent and by splitting the shape (12 parts, 56 with arm cutting).
- (c) One-sided: a vertex may move away from a boundary or slide along it by any length; the gap along the normal may
  shrink to a tenth at most and not below 1e-9 mesh spacings. Movement toward the boundary beyond that is taken out of
  the step. Plus the edge check of the last section.

## Alaska alone at 1/80, result fed back

Outline of the largest part in km after 10 / 20 runs. "Round" is the first run with compactness above 0.9.

| parameters | arm cutting | today | (c) | round: today / (c) | seconds for 20 runs: today / (c) |
|---|---|---|---|---|---|
| strength 1, coast_weight 0 | off | 6107 / 3202 | 485 / 484 | not in 20 / 4 | 11 / 5 |
| strength 1, coast_weight 0 | on | 2625 / 2625 | 488 / 487 | not in 20 / 4 | 8 / 10 |
| default | off | 7017 / 5179 | 7278 / 5371 | neither | 43 / 149 |
| default | on | 5361 / 4514 | 8601 / 7174 | neither | 35 / 140 |

Inputs scaled by 1 ± 1e-9: today 5856 / 1381 and 4981 / 660 in the first row, (c) round after 3 or 4 runs. In the first
run without arm cutting the area is missed by 105 % today and met by (c). No run in this table had a crossing.

![Without coast pull: the prototype reaches a circle](ak_nopull.png)

![Default parameters: the prototype follows the input coast](ak_default.png)

With default parameters the coast pull holds the walls to the input coast: after one run without arm cutting the
outline is on average 36 km from it with (c) and 152 km today. The pull, not the pinning, is what keeps these arms.

## Full maps

Worst area error is 0 on every map in this table for both.

| map | compactness: today / (c) | seconds: today / (c) | crossings: today / (c) |
|---|---|---|---|
| US states | 0.723 / 0.725 | 10 / 10 | 0 / 0 |
| Florida counties | 0.741 / 0.742 | 8 / 6 to 8 | 0 / 0 |
| Canada | 0.656 / 0.695 | 2 / 3 | 0 / 0 |
| South America | 0.736 / 0.737 | 2 / 2 | 0 / 0 |
| Europe | 0.705 / 0.707 | 4 / 3 to 4 | 0 / 0 |
| world | 0.701 / 0.699 | 56 / 52 to 59 | 0 / 0 |
| targets up to 2x | 0.701 / 0.713 | 113 / 150 to 210 | 0 / 0 (4 without the edge check) |

Peak memory is 0.37 to 0.58 GB for both.

![Canada: the map without area change that differs most](canada.png)

## Why it is not ready

- Michigan at zero: today 30 s, (c) not finished after 590 s (1.4 GB). Floors of 1e-2 and 1e-3 spacings did not finish
  in the 120 to 170 s they were given. Descents stall, and the mesh grows from about 4100 to 8000 vertices. In one
  traced descent the steps were refused because a zero region's area grew while its walls were in contact.
- Default parameters on Alaska: longer outlines with arm cutting and 3 to 4 times the run time.
- The existing test of the warning for a stalled descent at a very short border no longer gets the warning.

A floor of 1e-3 spacings (with an earlier form of the prototype) gave better default results on Alaska (4236 km after 20
runs with arm cutting, today 4514) but needed 14 runs to become round without coast pull.

## Crossings in today's code

A change of neighbors (release, zip or merge) is tested for the validity of the polygons it changes, not against
the edges of other regions. With population targets on all states (`load_us_states`, EPSG:5070) today's result has 17
edge crossings and an overlap of 1.6 % of the total area. Refusing changes whose new edges cross another edge removes
them, with the pinning left as it is.

| population targets | today | today with the edge check |
|---|---|---|
| edge crossings | 17 | 0 |
| overlap / total area | 1.6e-2 | 0 |
| worst area error | 100 % | 100 % |
| states off by > 0.1 % | 50 | 51 |
| compactness | 0.478 | 0.487 |
| seconds | 687 | 544 |

US states, Florida counties and Europe without area change give identical geometries with the check.

![Population targets: crossings today and with the edge check](crossings.png)

## Not tested

The population case with (c), zero values with (c) other than Michigan, maps on the sphere, merge_parts, the full test
file in one run, and whether PR 548's holding of zero regions could be removed.
