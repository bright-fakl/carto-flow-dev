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
- **Islands (not meshed) with each other, once, at the start.** Two islands of one region within the distance are bridged by the convex hull of the two, if the hull meets no other region, no large part of their own region and no bridge of another region. Pairs are taken from the nearest on, and only where not yet connected, so chains stay chains. The joined shape is meshed from 1 % of the region's area, otherwise it is one island. The region keeps its area.
- **Islands with their land.** An island (joined or not) within the distance of the meshed land of its region is removed, and its area goes to the meshed parts. **Only the distance counts**: no energy test and no check for water or land between.

## Island chains

Left: the input after joining. Right: the result.

![Florida Keys, US states](chains-keys.png)

![Florida counties](chains-florida.png)

- **Bridges between tiny islands are hairlines.** A convex hull of two specks is as narrow as the specks. Where such a chain is meshed or kept as an island, it shows as a thin line.
- **Some islands within the distance stay apart,** because the hull of the two meets land: on US states 30 pairs at the default and 103 at `"200 km"`, on Florida counties 14 at `"200 km"`.

| map, contact | islands before → after joining | newly meshed groups | islands absorbed by land | joining time (s) |
|---|---|---|---|---|
| US states, default | 776 → 197 | 3 | 158 | 0.11 |
| US states, 50 km | 776 → 103 | 5 | 95 | 0.19 |
| US states, 200 km | 776 → 78 | 7 | 72 | 0.37 |
| Canada, default | 25 → 15 | 1 | 14 | 0.00 |
| Florida counties, default | 121 → 87 | 1 | 15 | 0.02 |
| Florida counties, 200 km | 121 → 21 | 2 | 14 | 0.05 |
| Washington, Oregon counties, default | 54 → 40 | 1 | 20 | 0.02 |
| Michigan, Wisconsin counties, default | 126 → 92 | 0 | 22 | 0.03 |
| Maine, New Hampshire, Massachusetts counties, default | 237 → 114 | 2 | 50 | 0.02 |
| Virginia, Maryland, Delaware counties, default | 36 → 36 | 0 | 8 | 0.02 |

"Islands" counts the parts below 1 % of their region.

## Large contact distances

![US states at large contact distances](large-states.png)

![Canada](large-canada.png)

![Florida counties](large-florida.png)

![Washington and Oregon, Michigan and Wisconsin counties](large-washington-michigan.png)

Each island absorbed by its land below has a line to that land: blue over water only, red where it crosses another region.

![Islands absorbed at 200 km, US states](large-islands-states.png)

![Islands absorbed at 200 km, Florida counties](large-islands-florida.png)

- **All results are valid**, without overlaps or empty regions; every region keeps its area and no neighbor pair changes.
- **Islands are absorbed by their land only up to about 32 km** here, because farther ones are joined with each other first or are behind other land. The rule itself has no limit and no check for water or land between.
- **More merges than at the default** (US states 3 → 13 at 200 km, Michigan and Wisconsin 4 → 15), from the joined groups that become meshed parts.
- **Canada at 200 km** becomes one part with a deep round bay.
- **Cost.** Time grows where there are many coasts within the distance, because each is tried after every descent: up to 21 times `main` (Florida counties), little on US states at 50 km. Peak memory is below 480 MB except Florida counties at 200 km (780 MB).

| map, strength 0.3 | contact | merged pairs | parts | lost land | time (s), main → PR | peak memory (MB) |
|---|---|---|---|---|---|---|
| US states | 0.025 | 3 | 92 | 0.41 | 5.6 → 5.1 | 403 |
| US states | 0.05 | 7 | 66 | 0.60 | 5.6 → 5.4 | 407 |
| US states | 25 km | 7 | 64 | 0.60 | 5.6 → 6.5 | 416 |
| US states | 50 km | 11 | 55 | 0.65 | 5.6 → 11 | 403 |
| US states | 200 km | 13 | 53 | 0.58 | 5.6 → 19 | 407 |
| Canada | 200 km | 5 | 1 | 0.64 | 0.6 → 0.6 | 346 |
| Washington, Oregon counties | 200 km | 11 | 79 | 0.26 | 4.4 → 12 | 432 |
| Michigan, Wisconsin counties | 50 km | 14 | 165 | 0.54 | 8.7 → 85 | 456 |
| Michigan, Wisconsin counties | 200 km | 15 | 165 | 0.52 | 8.7 → 153 | 465 |
| Florida counties | 50 km | 8 | 75 | 0.50 | 5.9 → 76 | 443 |
| Florida counties | 200 km | 7 | 74 | 0.55 | 5.9 → 125 | 779 |
| Maine, New Hampshire, Massachusetts counties | 200 km | 12 | 47 | 0.56 | 4.6 → 22 | 434 |
| Virginia, Maryland, Delaware counties | 200 km | 2 | 171 | 0.37 | 20 → 70 | 432 |

## Findings

- **Most of the visible effect is islands.** On US states at the default, 776 islands become 197 by joining and 158 of those are absorbed by their land.
- **Contacts rarely arise during compaction.** Tension rounds each part and pulls its coast back, so most straits get wider. Contacts come mainly from the input.
- **The Straits of Mackinac do not merge at the default.** The two peninsulas of Michigan are 5.8 km apart in the input and the contact width is 9.7 km, but the mesh has a point spacing of about 20 km and its coasts are 11.5 km apart. Contact is measured on the mesh. `0.05` or `"25 km"` merges them.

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

## Numbers at the default distance

**Lost land** is the root-mean-square distance from the input coast to the coast of the result, zero where land still covers it, in point spacings. An absorbed island counts as lost where it was. **Roundness** is 1 for a circle, for the largest part of each region. **Neighbors** counts the neighbor pairs that differ. One run each, two threads; single times vary by about 20 %.

| map, strength | merged pairs | islands absorbed | parts | neighbors | lost land | roundness | time (s) | peak memory (MB) |
|---|---|---|---|---|---|---|---|---|
| US states, 0.3 | 3 | 158 | 829 → 92 | 0 of 107 | 0.22 → 0.41 | 0.711 → 0.715 | 5.6 → 5.1 | 399 → 403 |
| US states, 1 | 4 | 162 | 829 → 87 | 0 of 107 | 0.41 → 0.59 | 0.774 → 0.776 | 8.1 → 6.8 | 404 → 398 |
| Canada, 0.3 | 3 | 14 | 30 → 4 | | 0.42 → 0.76 | 0.687 → 0.696 | 0.6 → 0.7 | 348 → 346 |
| Canada, 1 | 3 | 14 | 30 → 4 | | 0.54 → 0.84 | 0.794 → 0.809 | 0.5 → 0.7 | 346 → 346 |
| South America, 0.3 | 1 | 0 | 15 → 14 | 0 of 22 | 0.38 → 0.38 | 0.735 → 0.734 | 2.3 → 1.6 | 359 → 355 |
| South America, 1 | 1 | 0 | 15 → 14 | 1 of 21 | 0.71 → 0.77 | 0.829 → 0.783 | 4.1 → 2.9 | 356 → 353 |
| Europe without Russia, 0.3 | 0 | 0 | 44 → 44 | 0 of 71 | unchanged | unchanged | 3.2 → 3.1 | 390 → 389 |
| Washington, Oregon counties, 0.3 | 3 | 20 | 139 → 103 | 0 of 181 | 0.19 → 0.25 | 0.711 → 0.710 | 4.4 → 4.8 | 428 → 423 |
| Washington, Oregon counties, 1 | 5 | 22 | 145 → 99 | 0 of 181 | 0.36 → 0.40 | 0.789 → 0.791 | 9.2 → 9.5 | 446 → 404 |
| Michigan, Wisconsin counties, 0.3 | 4 | 22 | 295 → 235 | 0 of 362 | 0.24 → 0.29 | 0.770 → 0.767 | 8.7 → 9.2 | 460 → 453 |
| Michigan, Wisconsin counties, 1 | 4 | 30 | 295 → 227 | 0 of 362 | 0.48 → 0.54 | 0.824 → 0.824 | 20 → 22 | 466 → 464 |
| Florida counties, 0.3 | 1 | 15 | 193 → 144 | 0 of 143 | 0.30 → 0.33 | 0.731 → 0.737 | 5.9 → 7.2 | 421 → 427 |
| Maine, New Hampshire, Massachusetts counties, 0.3 | 2 | 50 | 288 → 115 | 0 of 82 | 0.28 → 0.50 | 0.687 → 0.691 | 4.6 → 4.8 | 403 → 393 |
| Virginia, Maryland, Delaware counties, 0.3 | 0 | 8 | 199 → 191 | 0 of 347 | 0.26 → 0.27 | 0.751 → 0.750 | 20 → 20 | 475 → 470 |

All results are valid, without overlaps or empty regions. Every region keeps its area (on the Washington and Oregon counties at strength 1, `main` misses one region by 1.1 %; the pull request does not).

## Sphere

Landmasses that hold parts of one region which touch in the input are compacted together, and islands are joined within them. A chain of islands that reaches larger land is included; islands that are close only to each other stay separate, unlike in the plane. Parts that only approach during the compaction, on separate landmasses, do not merge, because the other landmass is a fixed obstacle then.

| map on the sphere, 0.3 | merged pairs | islands absorbed | parts | neighbors | time (s) |
|---|---|---|---|---|---|
| US states | 3 | 155 | 828 → 144 | 0 of 107 | 11 → 6.4 |
| US states, `"200 km"` | 13 | 72 | 828 → 53 | 0 of 107 | 11 → 21 |
| South America | 1 | 0 | 15 → 14 | 0 of 22 | 2.4 → 1.8 |
| Canada | 3 | 14 | 30 → 7 | | 2.2 → 0.9 |
| Washington, Oregon counties | 4 | 17 | 139 → 109 | 0 of 181 | 8.3 → 8.0 |

## Choices to judge

- **Bridge shape.** The convex hull of two islands needs no constant, but it is a hairline between specks. A minimum bridge width equal to the width of a collapsed arm (`release / 2 * sqrt(target area)`) would be an alternative from the existing settings; it was not tried.
- **What blocks a bridge.** The whole hull must be free, which is stricter than a free straight line, so some close islands stay apart.
- **Islands and their land.** An island within the contact distance of its region disappears, with no energy test and no check for water or land between.
- **Removed coast.** It follows `release` also at a large contact distance. A stretch that grew with the distance was not tried.
- **Energy test.** To keep large distances affordable, the energy test stops as soon as a change is refused by a lower bound, and keeps the part of the computation that does not depend on the trial. Zips use the same test; all results without merging are identical to `main`.

## For vertex tracking

Anchors of the vertices that remain are those they had. Following input vertices to the result (issue [540](https://github.com/bright-fakl/carto-flow/issues/540)) has to handle the vertices of the removed stretches, which have no counterpart after a merge; the two new edges, whose resampled vertices get anchors interpolated across the input gap; and absorbed islands, which have no vertices; and joined islands, whose bridges have no counterpart in the input.

## Not covered

- Parts that are close only through a short border between two other regions are not merged.
- Contact measured on the input outline instead of the mesh was not tried.
- Norway has one part in the clipped world data and was not run. Antarctica, a world map and maps with thousands of regions were not run.
