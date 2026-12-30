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
In the figures, "main" is without merging, "d74110a" is the earlier head of the pull request and "after" is the current one; red is the input outline and a blue frame marks a zoom. With the option off the results are identical to `main`.

## The option

| `merge_parts` | contact distance |
|---|---|
| `False` (default) | no merging |
| `True` | `0.025 * sqrt(target area)` |
| a number `c`, `0 < c < 1` | `c * sqrt(target area)`, relative like `release` |
| `"10 km"`, `"500 m"` | the same distance for every region |

Other values raise an error; a number of 1 or more suggests the text form. A distance needs coordinates with a unit of length (a projected coordinate system, converted if it is not in meters, or the sphere).

## The rule

Two parts of one region touch where their coasts are closer than the contact distance, with only water between them. With `merge_parts` on, the start runs in this order:

1. **Large (meshed) parts that touch merge**, from the nearest contact on, repeated until nothing more merges.
2. **Small islands** (below 1 % of their region, not meshed) **within the distance of a large part are absorbed**, if the shortest line between them crosses no other region or obstacle. They disappear and the large parts take their area. An absorbed island does not lead to farther ones.
3. **The remaining small islands of a region that are within the distance join**, from the nearest pair on, chains allowed. The facing stretches of the two coasts are removed and the ends connected, as for large parts, plus a band along the shortest line so that no bridge is narrower than a collapsed arm. A bridge never crosses other land.

The joined shapes are formed on the input outlines before the mesh is built, so a group of 1 % or more is already a part when step 1 runs.

- **Minimum width of every bridge:** `release / 2 * sqrt(target area)`, the width below which a thin arm counts as collapsed. A merge of large parts that would leave a narrower neck is not made.
- **During the run**, large parts merge and islands are absorbed as they come close, under the same water condition. A merge of large parts also needs that the boundary energy does not rise.
- **Area.** Every region keeps its area. A joined group that stays below 1 % keeps the added water as its own area, which is taken from the large parts of the region.

## Chains

![Synthetic chains](chains-shapes.png)

![Florida Keys, US states](chains-keys.png)

- **The hairlines are gone.** Every bridge has at least the collapsed width.
- **Specks look inflated.** The width is relative to the region, about 10 km on a US state: two specks close together become a blob of that width.
- **No bridge was cut by compaction:** on all maps below, no zip touched a bridge. A meshed chain is rounded and pulled in at its ends by tension.
- A speck next to a large island is now absorbed by it; next to a small island it joins with a narrow neck instead of a triangle.

## Maps, before and after

![US states](before-after-states.png)

![Canada](before-after-canada.png)

![Florida counties](before-after-florida.png)

| map, strength 0.3 | contact | parts: main, d74110a, after | lost land: main, d74110a, after | merged pairs | islands absorbed | time (s): main, d74110a, after | peak memory (MB) |
|---|---|---|---|---|---|---|---|
| US states | True | 829, 92, 146 | 0.22, 0.41, 0.35 | 1 | 571 | 5.6, 5.1, 6.3 | 416 |
| US states | 0.05 | 829, 66, 92 | 0.22, 0.60, 0.38 | 2 | 681 | 5.6, 5.4, 5.4 | 408 |
| US states | 25 km | 829, 64, 75 | 0.22, 0.60, 0.41 | 3 | 716 | 5.6, 6.5, 6.3 | 412 |
| US states | 50 km | 829, 55, 65 | 0.22, 0.65, 0.50 | 4 | 745 | 5.6, 11, 7.6 | 409 |
| US states | 200 km | 829, 53, 56 | 0.22, 0.58, 0.81 | 3 | 770 | 5.6, 19, 7.1 | 396 |
| Canada | True | 30, 4, 6 | 0.42, 0.76, 0.60 | 3 | 15 | 0.6, 0.7, 0.8 | 349 |
| Canada | 200 km | 30, 1, 4 | 0.42, 0.64, 0.67 | 3 | 20 | 0.6, 0.6, 0.7 | 347 |
| Washington, Oregon counties | True | 139, 103, 108 | 0.19, 0.25, 0.24 | 2 | 24 | 4.4, 4.8, 5.6 | 430 |
| Washington, Oregon counties | 50 km | 139, 79, 77 | 0.19, 0.26, 0.48 | 8 | 54 | 4.4, 12, 7.7 | 393 |
| Michigan, Wisconsin counties | True | 295, 235, 240 | 0.24, 0.29, 0.25 | 3 | 29 | 8.7, 9.2, 9.5 | 434 |
| Michigan, Wisconsin counties | 50 km | 295, 165, 168 | 0.24, 0.54, 0.95 | 3 | 124 | 8.7, 85, 32 | 475 |
| Michigan, Wisconsin counties | 200 km | 295, 165, 168 | 0.24, 0.52, 0.95 | 3 | 124 | 8.7, 153, 41 | 445 |
| Florida counties | True | 193, 144, 145 | 0.30, 0.33, 0.30 | 0 | 18 | 5.9, 7.2, 7.3 | 422 |
| Florida counties | 50 km | 193, 75, 78 | 0.30, 0.50, 2.35 | 2 | 112 | 5.9, 76, 20 | 423 |
| Florida counties | 200 km | 193, 74, 77 | 0.30, 0.55, 3.12 | 2 | 114 | 5.9, 125, 28 | 430 |
| Maine, New Hampshire, Massachusetts counties | True | 288, 115, 132 | 0.28, 0.50, 0.35 | 1 | 97 | 4.6, 4.8, 4.6 | 406 |
| Maine, New Hampshire, Massachusetts counties | 200 km | 288, 47, 50 | 0.28, 0.56, 1.13 | 3 | 235 | 4.6, 22, 7.8 | 389 |
| Virginia, Maryland, Delaware counties | True | 199, 191, 191 | 0.26, 0.27, 0.27 | 0 | 8 | 20, 20, 19 | 462 |
| Virginia, Maryland, Delaware counties | 200 km | 199, 171, 171 | 0.26, 0.37, 0.58 | 0 | 28 | 20, 70, 47 | 457 |

**Lost land** is the root-mean-square distance from the input coast to the coast of the result, zero where land still covers it, in point spacings. All results are valid, without overlaps or empty regions, every region keeps its area and no neighbor pair changes (except one on South America at strength 1, as at d74110a).

- **At large distances almost all islands are absorbed by their land** (all 770 on US states at 200 km), because absorption comes before joining and has no distance limit other than the contact distance. Little is left to chain. Lost land rises accordingly, most on Florida counties (the Keys).
- **Large distances are much cheaper** than at d74110a.

| added water kept by groups below 1 % | at True | largest share of a region |
|---|---|---|
| US states | 4,750 km² | 0.8 % |
| Canada | 46,600 km² | 0.5 % |
| Florida counties | 66 km² | 1.9 % |
| Michigan, Wisconsin counties | 49 km² | 0.7 % |
| Maine, New Hampshire, Massachusetts counties | 98 km² | 0.9 % |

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

![Test shapes](shapes.png)

## Sphere

Landmasses that hold parts of one region which touch in the input are compacted together, and islands are joined within them. A chain of islands that reaches larger land is included; islands that are close only to each other stay separate, unlike in the plane. Parts that only approach during the compaction, on separate landmasses, do not merge.

| map on the sphere, 0.3 | contact | parts: main, after | merged pairs | islands absorbed | time (s): main, after |
|---|---|---|---|---|---|
| US states | True | 828, 191 | 1 | 572 | 11, 7.3 |
| US states | 200 km | 828, 55 | 4 | 770 | 11, 8.2 |
| South America | True | 15, 14 | 1 | 0 | 2.4, 1.8 |
| Canada | True | 30, 9 | 3 | 15 | 2.2, 1.0 |
| Washington, Oregon counties | True | 139, 113 | 3 | 22 | 8.3, 8.3 |

## Choices to judge

- **Width of specks.** The minimum width inflates small islands of large regions.
- **Narrow necks of large parts are now refused**, not widened: one merge fewer at True on US states, Florida counties and Michigan and Wisconsin counties each. Widening a mesh merge would need added vertices or a longer removed stretch.
- **Absorption at large distances** removes nearly all islands that have open water to their land, however far.
- **Blocking.** A bridge is not made if it touches other land, so some close islands stay apart.
- **The Straits of Mackinac** do not merge at the default; `0.05` or `"25 km"` merges them.

## For vertex tracking

Anchors of the vertices that remain are those they had. Following input vertices to the result (issue [540](https://github.com/bright-fakl/carto-flow/issues/540)) has to handle the vertices of the removed stretches, which have no counterpart after a merge; the two new edges, whose resampled vertices get anchors interpolated across the input gap; and absorbed islands, which have no vertices; and joined islands, whose bridges have no counterpart in the input.

## Not covered

- Parts that are close only through a short border between two other regions are not merged.
- Contact measured on the input outline instead of the mesh was not tried.
- Norway has one part in the clipped world data and was not run. Antarctica, a world map and maps with thousands of regions were not run.
