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
- **A thin arm is zipped only if that does not raise the energy.** With `coast_weight` above 0 most zips are now refused and narrow land stays as a thin strip. This is new compared with the study and is the main thing to judge (see "Zips" below).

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
| US states, 0.3 | 0.75 → 0.25 | 0.37 → 0.24 | 0.738 → 0.711 | 0 of 107 |
| US states, 1 | 1.48 → 0.51 | 0.74 → 0.52 | 0.794 → 0.775 | 0 |
| South America, 0.3 | 0.60 → 0.37 | 0.49 → 0.37 | 0.753 → 0.740 | 0 |
| South America, 1 | 1.26 → 0.70 | 1.56 → 0.94 | 0.850 → 0.833 | 0 |
| South America on the sphere, 0.3 | 1.45 → 0.33 | 0.49 → 0.34 | 0.755 → 0.741 | 0 |
| South America on the sphere, 1 | 3.27 → 0.67 | 1.42 → 0.83 | 0.854 → 0.833 | 0 |
| Europe on the sphere, 0.3 | 0.91 → 0.29 | 0.44 → 0.30 | 0.679 → 0.646 | 0 of 17 |
| 432 districts, 0.3 | 1.40 → 0.32 | 0.44 → 0.33 | 0.727 → 0.707 | 2 of 1128 |
| 432 districts, 1 | 2.31 → 0.65 | 0.83 → 0.69 | 0.790 → 0.788 | 2 |
| 781 counties, 0.3 | 1.18 → 0.21 | 0.29 → 0.22 | 0.795 → 0.790 | 2 of 1980 |
| 781 counties, 1 | 2.72 → 0.40 | 0.59 → 0.41 | 0.844 → 0.838 | 6 |
| Norway, 0.3 | 7.14 → 0.36 | 0.71 → 0.35 | 0.562 → 0.256 | |
| Canada, 0.3 | 0.92 → 0.51 | 0.55 → 0.44 | 0.815 → 0.727 | |

All results are valid, with no overlaps and no empty regions. Norway and Canada lose roundness because the result keeps their shape: before, the north of Norway is removed and the rest is a rounder body.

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

Compaction zips an arm whose walls come closer than half the release length. The new term holds an arm, so the two can work against each other. On the 781 counties the arm in question is a barrier island about as wide as the zip width. It meets a county border near its tip, so one zip removes only two boundary edges on each wall. The pull of lost land, from the input coast next to the cut and farther along the island, then draws the stub out again, and the next round cuts it again: 34 rounds instead of 16.

The pull request makes a zip only if the energy does not rise: the tension the zip saves must be at least what it costs in the two coast terms. No area is adjusted and no vertex is moved for the comparison, and no point of the input outline is dropped. There is no new constant. With `coast_weight=0` every collapsed arm is zipped, as before.

The effect is that the pull mostly wins: 21 of 25 zip attempts are refused on the counties and 80 of 89 on the districts (strength 0.3). A test spike 1 % of the region width, which `main` zips, is now kept.

| 781 counties, strength 0.3 | lost land | rounds | time (s) |
|---|---|---|---|
| before (`main`) | 1.18 | 16 | 66 to 88 |
| give up only the points nearest to the cut | 0.92 | 34 | 137 to 156 |
| give up those and thin input land nearby (two tuned constants) | 1.12 | 17 | 85 to 110 |
| zip only if the energy does not rise (pull request) | 0.21 | 17 | 65 to 78 |
| no zips while the coast is pulled (not implemented) | 0.20 | 11 | 43 |

The last row is a simpler rule that was measured for comparison: skip zips whenever `coast_weight` is above 0.

| map, strength | pull request: lost land, rounds, time (s) | no zips: lost land, rounds, time (s) |
|---|---|---|
| 432 districts, 0.3 | 0.32, 17, 65 | 0.31, 10, 43 |
| 432 districts, 1 | 0.65, 20, 102 | 0.59, 15, 71 |
| 781 counties, 0.3 | 0.21, 17, 65 | 0.20, 11, 43 |
| 781 counties, 1 | 0.40, 20, 149 | 0.41, 13, 104 |

It is faster than both `main` and the pull request, with about the same lost land. The difference in behavior is that the pull request still zips an arm that costs less in the coast terms than it saves in tension. All results with either rule are valid and no warnings were raised.

## Other parameters

US states. Neighbor pairs that differ: 0, except 3 with target areas.

| setting | lost land | coast distance | roundness | time (s) |
|---|---|---|---|---|
| `adhesion=-1` | 0.72 → 0.25 | 0.40 → 0.27 | 0.756 → 0.731 | 5.3 → 6.1 |
| `adhesion=1` | 0.73 → 0.24 | 0.36 → 0.22 | 0.691 → 0.656 | 4.4 → 4.5 |
| `release=0.15` | 0.77 → 0.25 | 0.37 → 0.25 | 0.738 → 0.715 | 5.5 → 7.9 |
| strength 1, `coast_floor=1` | 1.44 → 0.51 | 0.71 → 0.51 | 0.785 → 0.773 | 8.1 → 6.4 |
| target areas 0.8 to 1.25 times | 1.45 → 0.47 | 0.71 → 0.52 | 0.744 → 0.725 | 14.5 → 24.8 |
| strength 1, `allow_split` | 1.48 → 0.51 | 0.74 → 0.52 | 0.794 → 0.775 | 6.1 → 6.6 |

![Options](options.png)

## Run time and memory

One run each, two threads. Single runs vary by about 20 %.

| map, strength | time (s) | rounds | peak memory (MB) |
|---|---|---|---|
| US states, 0.3 and 1 | 4.8 → 5.4 and 6.2 → 6.7 | unchanged | about 400, unchanged |
| 432 districts, 0.3 | 55 to 70 → 65 to 75 | 15 → 17 | 473 → 476 |
| 432 districts, 1 | 82 to 85 → 102 to 113 | 17 → 20 | 475 → 473 |
| 781 counties, 0.3 | 66 to 88 → 65 to 78 | 16 → 17 | 541 → 542 |
| 781 counties, 1 | 122 to 131 → 149 | 16 → 20 | about 550, unchanged |

- **Memory.** With the allocator set to return freed memory to the system, peak memory is the same before and after. With default settings it varies by 100 MB and more between runs of the same code. This explains the rise on the districts that the study reported.
- **Run time.** The districts and the counties at strength 1 take up to 35 % longer, with more rounds, and the zip test itself takes a few seconds. Target areas take 70 % longer on the US states (15 → 21 rounds).

## Not covered

- A release that cuts a land connection did not occur in any of the runs with `allow_split`.
- Merging the parts of one region (issue [539](https://github.com/bright-fakl/carto-flow/issues/539)) is not built. A merge would have to give both parts one landmass number; old coasts along the strait then lie inside land and cost nothing.
- Antarctica, a full world map and maps with thousands of regions were not run.
