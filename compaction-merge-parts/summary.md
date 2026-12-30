---
title: "Compaction: merging parts of a region that touch"
description: compact_coverage can merge the parts of one region that touch, at a relative or absolute contact distance; figures, large distances, what merges on real maps and the cost.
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
In the figures, "before" is `main`, "after" is the pull request with `merge_parts=True` unless a panel says otherwise, red is the input outline and a blue frame marks a zoom. Each row uses the same settings before and after. With the option off the results are identical to `main`.

## The option

| `merge_parts` | contact distance |
|---|---|
| `False` (default) | no merging |
| `True` | `0.025 * sqrt(target area)` |
| a number `c`, `0 < c < 1` | `c * sqrt(target area)`, relative like `release` |
| `"10 km"`, `"500 m"` | the same distance for every region |

Other values raise an error; a number of 1 or more suggests the text form. A distance needs coordinates with a unit of length (a projected coordinate system, converted if it is not in meters, or the sphere).

## The rule

- Two parts of one region touch where their coasts are closer than the contact distance, with nothing between them.
- What touches in the input merges before the first descent, which would otherwise move the parts apart. Later contacts merge after a descent.
- A stretch of coast is removed from both parts and the four ends are joined by two edges. No vertex moves or is added. How much coast is removed follows `release` (at least 1.5 release lengths), not the contact distance.
- A merge of meshed parts is made only if the added area is water and the boundary energy does not rise, the test that zips already pass.
- A small island (not meshed) within the contact distance of the land of its region is removed, and its area goes to the meshed parts. **Only the distance counts for islands**: no energy test and no check for water or land between.

## Large contact distances

![US states at large contact distances](large-states.png)

![Florida counties](large-florida.png)

![Washington and Oregon, Michigan and Wisconsin counties](large-washington-michigan.png)

Each absorbed island below has a line to the land of its region on the input: blue over water only, red where it crosses land of another region.

![Islands absorbed at 200 km, US states](large-islands-states.png)

![Islands absorbed at 200 km, Florida counties](large-islands-florida.png)

- **Islands vanish across wide water.** On US states at `"200 km"` all 770 islands are absorbed, 25 of them more than 50 km from their state, the farthest 183 km (off Florida). On Florida counties the farthest is 114 km.
- **Across other land this was rare here.** 4 islands of Florida counties have another county's land, up to 5 km of it, between them and their county. None on US states. The rule does not check for it, so on other maps it can be more.
- **Merges of meshed parts grow only a little** (US states: 2 at the default, 6 at 50 km; Washington and Oregon counties: 2 and 8). The two new edges are about twice as long as the gap, and the removed coast stays about 1.5 release lengths per side, so the energy test refuses wide gaps.
- **All results are valid**, without overlaps or empty regions; every region keeps its area and no neighbor pair changes.
- **Cost.** Peak memory stays between 380 and 530 MB. Time grows where there are many coasts within the distance, because each is tried after every descent: up to 8 times `main` (Florida counties), little on US states.

| map, strength 0.3 | contact | merged pairs | islands absorbed | parts | lost land | time (s) | peak memory (MB) |
|---|---|---|---|---|---|---|---|
| US states | main | | | 829 | 0.22 | 5.6 | 399 |
| US states | 0.025 | 2 | 515 | 312 | 0.28 | 5.9 | 407 |
| US states | 0.05 | 3 | 658 | 168 | 0.33 | 5.4 | 399 |
| US states | 10 km | 3 | 557 | 269 | 0.29 | 5.9 | 402 |
| US states | 25 km | 5 | 706 | 118 | 0.38 | 6.1 | 408 |
| US states | 50 km | 6 | 742 | 81 | 0.50 | 9.1 | 405 |
| US states | 100 km | 5 | 758 | 66 | 0.65 | 9.1 | 401 |
| US states | 200 km | 4 | 770 | 55 | 0.81 | 9.2 | 409 |
| US states | 0.99 | 4 | 770 | 55 | 0.81 | 9.4 | 399 |
| Washington, Oregon counties | 50 km | 8 | 54 | 77 | 0.48 | 12.2 (main 4.4) | 417 |
| Washington, Oregon counties | 200 km | 8 | 54 | 77 | 0.48 | 12.2 | 393 |
| Michigan, Wisconsin counties | 50 km | 4 | 124 | 167 | 0.95 | 34 (main 8.7) | 476 |
| Michigan, Wisconsin counties | 200 km | 4 | 124 | 167 | 0.95 | 43 | 438 |
| Florida counties | 50 km | 3 | 112 | 78 | 2.36 | 42 (main 5.9) | 426 |
| Florida counties | 200 km | 3 | 114 | 76 | 3.12 | 49 | 418 |
| Maine, New Hampshire, Massachusetts counties | 50 km | 3 | 235 | 50 | 1.13 | 10 (main 4.6) | 384 |
| Maine, New Hampshire, Massachusetts counties | 200 km | 3 | 235 | 50 | 1.13 | 10 | 384 |
| Virginia, Maryland, Delaware counties | 50 km | 0 | 28 | 171 | 0.58 | 57 (main 20) | 524 |
| Virginia, Maryland, Delaware counties | 200 km | 0 | 28 | 171 | 0.58 | 57 | 477 |

Also run at 200 km: US states at strength 1 (5 merges, 770 islands, 10 s) and on the sphere (5, 770, 9.5 s), Canada (3, 19) and South America (1, 0).

## Findings

- **Most of the visible effect is islands.** On US states 515 of 770 islands are absorbed, and 2 pairs of larger parts merge. On every map tested, merges of meshed parts number 0 to 4.
- **Contacts rarely arise during compaction.** Tension rounds each part and pulls its coast back, so most straits get wider. Contacts come mainly from the input.
- **The Straits of Mackinac do not merge at the default.** The two peninsulas of Michigan are 5.8 km apart in the input and the contact width is 9.7 km, but the mesh has a point spacing of about 20 km and its coasts are 11.5 km apart. Contact is measured on the mesh. `0.05` or `"25 km"` merges them.
- On the planar maps below, 18 pairs of meshed parts have water between them and are closer than the contact width in the input; 13 merge. In 4 of the others the resampled coasts are farther apart than the width; in one (Argentina) the merge would raise the energy.

## Test shapes

![Test shapes](shapes.png)

Two squares 6 apart, with a contact width of 3.5, merge because rounding brings their sides together; 25 apart they do not. A region between the parts blocks the merge. A second contact of the same two parts stays open as an inlet.

## Maps at the default contact distance

![US states, strength 0.3](states.png)

![US states, strength 1](states-strength1.png)

![Canada, strength 0.3](canada.png)

![Canada, strength 1](canada-strength1.png)

![South America](south-america.png)

![Washington and Oregon counties, strength 0.3](washington.png)

![Washington and Oregon counties, strength 1](washington-strength1.png)

![Michigan and Wisconsin counties](michigan-wisconsin.png)

![Maine, New Hampshire and Massachusetts counties](maine.png)

## Numbers

**Lost land** is the root-mean-square distance from the input coast to the coast of the result, zero where land still covers it, in point spacings. An absorbed island counts as lost where it was. **Roundness** is 1 for a circle, for the largest part of each region. **Neighbors** counts the neighbor pairs that differ. One run each, two threads; single times vary by about 20 %.

| map, strength | merged pairs | islands absorbed | parts | neighbors | lost land | roundness | time (s) | peak memory (MB) |
|---|---|---|---|---|---|---|---|---|
| US states, 0.3 | 2 | 515 | 829 → 312 | 0 of 107 | 0.22 → 0.28 | 0.711 → 0.719 | 5.9 → 6.1 | 419 → 408 |
| US states, 1 | 3 | 558 | 829 → 268 | 0 of 107 | 0.41 → 0.50 | 0.774 → 0.777 | 8.2 → 7.8 | 412 → 416 |
| Canada, 0.3 | 3 | 15 | 30 → 12 | | 0.42 → 0.58 | 0.687 → 0.678 | 0.6 → 0.7 | 347 → 347 |
| Canada, 1 | 3 | 15 | 30 → 12 | | 0.54 → 0.71 | 0.794 → 0.796 | 0.5 → 0.6 | 346 → 347 |
| South America, 0.3 | 1 | 0 | 15 → 14 | 0 of 22 | 0.38 → 0.38 | 0.735 → 0.734 | 1.8 → 1.7 | 359 → 355 |
| South America, 1 | 1 | 0 | 15 → 14 | 1 of 21 | 0.71 → 0.77 | 0.829 → 0.783 | 4.2 → 2.9 | 356 → 356 |
| Europe without Russia, 0.3 | 0 | 0 | 44 → 44 | 0 of 71 | unchanged | unchanged | 3.3 → 3.4 | 394 → 388 |
| Washington, Oregon counties, 0.3 | 2 | 21 | 139 → 116 | 0 of 181 | 0.19 → 0.23 | 0.711 → 0.712 | 4.4 → 5.2 | 424 → 434 |
| Washington, Oregon counties, 1 | 4 | 29 | 145 → 106 | 0 of 181 | 0.36 → 0.38 | 0.789 → 0.791 | 8.8 → 9.3 | 436 → 432 |
| Michigan, Wisconsin counties, 0.3 | 4 | 32 | 295 → 259 | 0 of 362 | 0.24 → 0.27 | 0.770 → 0.778 | 8.8 → 11.4 | 462 → 493 |
| Michigan, Wisconsin counties, 1 | 4 | 41 | 295 → 250 | 0 of 362 | 0.48 → 0.50 | 0.824 → 0.824 | 20.4 → 21.9 | 455 → 465 |
| Florida counties, 0.3 | 1 | 18 | 193 → 174 | 0 of 143 | 0.30 → 0.30 | 0.731 → 0.733 | 6.0 → 6.9 | 419 → 432 |
| Maine, New Hampshire, Massachusetts counties, 0.3 | 1 | 91 | 288 → 196 | 0 of 82 | 0.28 → 0.33 | 0.687 → 0.693 | 4.6 → 5.6 | 404 → 410 |
| Virginia, Maryland, Delaware counties, 0.3 | 0 | 8 | 199 → 191 | 0 of 347 | 0.26 → 0.27 | 0.751 → 0.750 | 20.0 → 19.9 | 455 → 456 |

All results are valid, without overlaps or empty regions. Every region keeps its area (on the Washington and Oregon counties at strength 1, `main` misses one region by 1.1 %; the pull request does not).

## Sphere

Landmasses that hold parts of one region which touch in the input are compacted together. Parts that only approach during the compaction, on separate landmasses, do not merge, because the other landmass is a fixed obstacle then.

| map on the sphere, 0.3 | merged pairs | islands absorbed | parts | neighbors | time (s) |
|---|---|---|---|---|---|
| US states | 2 | 525 | 828 → 302 | 0 of 107 | 11.0 → 7.3 |
| South America | 1 | 0 | 15 → 14 | 0 of 22 | 2.4 → 1.9 |
| Canada | 3 | 13 | 30 → 14 | | 2.2 → 0.9 |
| Washington, Oregon counties | 3 | 19 | 139 → 117 | 0 of 181 | 8.4 → 8.1 |

## Choices to judge

- **Islands.** An island within the contact distance of its region disappears; unlike a merge of larger parts, this has no energy test and no check for water or land between them. With a large distance the islands go wherever they are. Alternatives are a check that the line to the region crosses no other land, or merging meshed parts only.
- **Removed coast.** It follows `release` also at a large contact distance. A stretch that grew with the distance would remove more coast than the arm width the mesh is built for, and was not tried.
- **Energy test.** To keep large distances affordable, the energy test now stops as soon as a change is refused by a lower bound, and keeps the part of the computation that does not depend on the trial. Zips use the same test; all results without merging are identical to `main`, and results with `True` are identical to those before this change.

## For vertex tracking

Anchors of the vertices that remain are those they had. Following input vertices to the result (issue [540](https://github.com/bright-fakl/carto-flow/issues/540)) has to handle the vertices of the removed stretches, which have no counterpart after a merge; the two new edges, whose resampled vertices get anchors interpolated across the input gap; and absorbed islands, which have no vertices.

## Not covered

- Parts that are close only through a short border between two other regions are not merged.
- Contact measured on the input outline instead of the mesh was not tried.
- Norway has one part in the clipped world data and was not run. Antarctica, a world map and maps with thousands of regions were not run.
