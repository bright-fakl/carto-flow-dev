---
title: "Compaction: keeping arms and peninsulas (lost land)"
description: compact_coverage also pulls the coast back toward parts of the input outline that no land covers any more, per landmass; figures, lost land, roundness, run time, memory, and where the gain is small.
kind: pr
pr: 543
url: https://github.com/bright-fakl/carto-flow/pull/543
topic: compaction
project: carto-flow
branch: feat/compaction-lost-land
base: main
date: 2026-12-29
related: compaction-two-way-coast, compaction-coast-pull
---
In the figures, "before" is `main`, "after" is the pull request, red is the input outline and a blue frame marks a zoom. Each row uses the same settings before and after.

## What changes

- A second coast term, with the same weight as `coast_weight` and no new parameter. It takes points along the input outline. A point that no land covers is pulled toward the nearest coast; a covered point costs nothing.
- Each landmass of the input is pulled only toward its own coast, and only its own land covers its points.
- Every map with a coast changes. Less land is lost, shapes are a little less round, and corners stay sharper.
- **A zip gives up points.** This rule is new compared with the study and is the main thing to judge (see "Zips" below).

## Test shapes

Share of the arm length that is lost, default settings:

| shape | before | after |
|---|---|---|
| arm width 10 | 82 % | 15 % |
| arm width 20 | 74 % | 12 % |
| arm width 40 | 55 % | 3 % |
| arm width 80 | 1 % | 0 % |
| long arm, separate land beside it | 44 % | 5 % |
| long arm, separate land beyond the tip | 40 % | 5 % |
| arm with small islands | 57 % | 6 % |

With the pull going to any landmass, the arm beside close land loses 31 %, and with close land beyond its tip 12 %. The pull to its own coast gives 5 % in both.

![Arms of four widths](arms.png)

![Separate land and small islands next to an arm](own-coast.png)

![Bays, a thin isthmus, a short land connection](bay.png)

Corners are visibly sharper after the change (squares, the mouth of the wide bay).

## Maps

**Lost land** is the root-mean-square distance from the input coast to the result coast of the same landmass, zero where land still covers the input coast. **Coast distance** is from the result coast to the input coast. Both are in point spacings. **Roundness** is 1 for a circle, for the largest part of each region. **Neighbors** is the number of neighbor pairs that differ between before and after.

| map, strength | lost land | coast distance | roundness | neighbors |
|---|---|---|---|---|
| US states, 0.3 | 0.75 → 0.27 | 0.37 → 0.24 | 0.738 → 0.711 | 0 of 107 |
| US states, 1 | 1.48 → 0.54 | 0.74 → 0.52 | 0.794 → 0.778 | 0 |
| South America, 0.3 | 0.60 → 0.37 | 0.49 → 0.37 | 0.753 → 0.740 | 0 |
| South America, 1 | 1.26 → 0.70 | 1.56 → 0.94 | 0.850 → 0.833 | 0 |
| South America on the sphere, 0.3 | 1.45 → 0.33 | 0.49 → 0.34 | 0.755 → 0.741 | 0 |
| South America on the sphere, 1 | 3.27 → 0.67 | 1.42 → 0.83 | 0.854 → 0.833 | 0 |
| Europe on the sphere, 0.3 | 0.91 → 0.29 | 0.44 → 0.30 | 0.679 → 0.646 | 0 of 17 |
| 432 districts, 0.3 | 1.40 → 0.83 | 0.44 → 0.31 | 0.727 → 0.701 | 2 of 1128 |
| 432 districts, 1 | 2.31 → 0.99 | 0.83 → 0.61 | 0.790 → 0.780 | 3 |
| 781 counties, 0.3 | 1.18 → **1.12** | 0.29 → 0.21 | 0.795 → 0.783 | 2 of 1980 |
| 781 counties, 1 | 2.72 → 1.36 | 0.59 → 0.41 | 0.844 → 0.838 | 6 |
| Norway, 0.3 | 7.14 → 0.36 | 0.71 → 0.35 | 0.562 → 0.256 | |
| Canada, 0.3 | 0.92 → 0.51 | 0.55 → 0.44 | 0.815 → 0.727 | |

All results are valid, with no overlaps and no empty regions. Norway and Canada lose roundness because the result keeps their shape: before, the north of Norway is removed and the rest is a rounder body.

On the districts, most of the remaining lost land after the change comes from one small separate landmass of two district parts, which loses more than half of its area both before and after. Without it, the value at strength 0.3 is about 0.44 (before: about 1.2). The cause of that area loss was not examined.

![Norway](norway.png)

![US states, strength 0.3](us-s03.png)

![US states, strength 1](us-s1.png)

![Canada](canada.png)

![South America, strength 0.3](sa-s03.png)

![South America, strength 1](sa-s1.png)

![Sphere](sphere.png)

![432 districts, strength 0.3](districts-s03.png)

![432 districts, strength 1](districts-s1.png)

![781 counties, strength 0.3](counties-s03.png)

![781 counties, strength 1](counties-s1.png)

## Zips

Compaction zips an arm whose walls come closer than half the release length. The new term holds an arm, and where the input arm is about that narrow, the two work against each other: the arm was cut, grew back, and was cut again. On a test spike this took 14 rounds. On the 781 counties (a barrier island) it took 34 rounds instead of 16, and 156 s instead of 75 s.

The pull request gives up, after a zip:

1. the points whose nearest coast is the boundary that is cut off, and
2. the points where the input land is narrower than the release length, within 0.5 × √(region area) of that boundary.

The price is that long, very narrow input land that compaction zips is not held. On the 781 counties at strength 0.3 the gain then almost disappears (1.18 → 1.12).

| rule, 781 counties at 0.3 | lost land | rounds | time |
|---|---|---|---|
| before (`main`) | 1.18 | 16 | 66 to 88 s |
| rule 1 only | 0.92 | 34 | 137 to 156 s |
| rules 1 and 2 (pull request) | 1.12 | 17 | 85 to 110 s |

The alternative is rule 1 alone: more narrow land is kept on such maps, at about twice the run time. Both constants of rule 2 were chosen from a few runs on this map and the US states.

## Other parameters

US states. Neighbor pairs that differ: 0, except 2 with `release=0.15` and 1 with target areas.

| setting | lost land | coast distance | roundness | time (s) |
|---|---|---|---|---|
| `adhesion=-1` | 0.72 → 0.28 | 0.40 → 0.27 | 0.756 → 0.732 | 5.3 → 5.5 |
| `adhesion=1` | 0.73 → 0.27 | 0.36 → 0.22 | 0.691 → 0.652 | 4.4 → 4.1 |
| `release=0.15` | 0.77 → 0.45 | 0.37 → 0.25 | 0.738 → 0.719 | 5.5 → 6.5 |
| strength 1, `coast_floor=1` | 1.44 → 0.52 | 0.71 → 0.51 | 0.785 → 0.773 | 8.1 → 6.2 |
| target areas 0.8 to 1.25 times | 1.45 → 0.51 | 0.71 → 0.54 | 0.744 → 0.721 | 14.5 → 21.4 |
| strength 1, `allow_split` | 1.48 → 0.54 | 0.74 → 0.52 | 0.794 → 0.778 | 6.1 → 6.7 |

![Options](options.png)

## Run time and memory

One run each, two threads. Single runs vary by about 20 %.

| map, strength | time (s) | peak memory (MB) |
|---|---|---|
| US states, 0.3 and 1 | 4.8 → 5.1 and 6.2 → 6.9 | about 400, unchanged |
| 432 districts, 0.3 | 55 to 70 → 49 to 63 | 473 → 478 |
| 432 districts, 1 | 82 to 85 → 84 to 91 | 475 → 474 |
| 781 counties, 0.3 | 66 to 88 → 85 to 110 | 541 → 544 |
| 781 counties, 1 | 131 → 126 | about 550, unchanged |

- **Memory.** With the allocator set to return freed memory to the system, peak memory is the same before and after. With default settings it varies by 100 MB and more between runs of the same code. This explains the rise on the districts that the study reported.
- **Run time.** The covered test counts a stretch of coast that lies wholly to one side of a point by its two ends, which keeps the cost of the new term low. The 781 counties at strength 0.3 and the target areas are 25 to 50 % slower.

## Not covered

- A release that cuts a land connection did not occur in any of the runs with `allow_split`.
- Merging the parts of one region (issue [539](https://github.com/bright-fakl/carto-flow/issues/539)) is not built. A merge would have to give both parts one landmass number; old coasts along the strait then lie inside land and cost nothing.
- Antarctica, a full world map and maps with thousands of regions were not run.
