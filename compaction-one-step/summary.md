---
title: "Compaction: one step instead of five gets worse on several options"
description: Applying strength and adhesion at once halves the run time, but gives less compact regions with adhesion 1 and with zero target values, and more changed neighbors at strength 1. No pull request for it. Island placement with a spatial index is in PR 552.
kind: exploration
topic: compaction
project: carto-flow
base: main
date: 2027-01-02
issue: 544
---
Two speed changes were to be made to compaction. The second, island placement, is in pull request 552. The first,
applying `strength` and `adhesion` in one step instead of five, has **no pull request**: it was to be dropped if it got
worse on options that the [speed study](../compaction-speed-study/summary.md) had not tried, and it does. The change is
kept on a local branch.

## Short answer

- Run time over 74 pairs of runs: × 0.56 (1081 s to 608 s).
- Mean compactness over the same runs is unchanged (+0.001; 43 rounder, 19 less round by more than 0.002), but the
  losses are concentrated: **adhesion 1** and **zero target values**.
- All results are valid polygons without empty regions, except that Europe compacted on the sphere has one invalid
  region with five steps and with one step. There are no new warnings. Area errors stay below 0.07 %.

## What gets worse

| case | measure | five steps | one step |
|---|---|---|---|
| adhesion 1, Europe, flow result | compactness | 0.632 | 0.579 |
| adhesion 1, South America, areas kept | compactness | 0.685 | 0.634 |
| adhesion 1, South America, flow result | compactness | 0.658 | 0.629 |
| adhesion 1, US, flow result | compactness | 0.512 | 0.493 |
| Europe, two targets of zero | compactness | 0.666 | 0.587 |
| South America, one target of zero, strength 1 | compactness of the least compact region | 0.453 | 0.245 |
| US flow result, three targets of zero, strength 1 | neighbor pairs lost + gained | 3 + 3 | 6 + 6 |
| US flow result, strength 1 (also with `allow_split`) | neighbor pairs lost + gained | 2 + 2 | 6 + 7 |
| coast floor 1, Europe, flow result, strength 1 | compactness | 0.740 | 0.719 |
| coast floor 1, US, flow result, strength 1 | smallest coast relative to its floor | 1.00 | 0.98 |
| Europe, flow result, strength 1, runs perturbed by 1e-12 | largest difference of a region between runs | 8 % | 75 % |

![Adhesion 1: input, five steps, one step](adhesion1.png)

With two targets of zero the run ends early: borders and coasts stay close to the rough input outlines. No warning
says so.

![Europe with two targets of zero: input, five steps, one step](zero.png)

At strength 1 the US result is rounder with one step, and changes more neighbors.

![US flow result at strength 1: input, five steps, one step](strength1.png)

Smaller losses:

- Relative overlap area rises in some strength 1 runs, from below 1e-6 to at most 5e-6 (US and Europe), and from
  2e-5 to 1e-4 on Europe with zero targets, whose input already has overlaps.
- The largest area error rises from about 0.0002 % to 0.04 to 0.06 % on some US runs at strength 1.
- South America, flow result, default: the typical difference between perturbed runs is 0.6 % of a region against
  0.05 %.

## What does not get worse

- `merge_parts` and `min_part_area` (10 cases with each or both maps): the same or rounder, fewer or equal neighbor
  changes, run time about halved.
- Adhesion -1: close to five steps, both ways (compactness -0.016 to +0.014).
- `release` 0.01 and 0.2: mixed, small differences.
- The sphere: compactness the same or higher on the cases that both ran. The US flow result on the sphere took
  315 s with one step; with five steps it had not finished after 8 minutes and was stopped.
- Landmarks: every point stays inside its region.
- Spread between perturbed runs, other than the two cases above: smaller with one step (US flow result at strength 1:
  largest difference 111 % to 34 %).

## Default settings

![Default settings: input, five steps, one step](default.png)

## Island placement with a spatial index

Geometries are bit-identical to `main` on 37 cases (432 congressional districts, US with Alaska, South America, Europe; flow results and kept areas;
`merge_parts`, `min_part_area`, zero targets, landmarks). Total run time × 0.95.

## Districts

432 congressional districts with their areas kept:

| | five steps | one step | spatial index only |
|---|---|---|---|
| run time | 95 s | 33 s | 92 s |
| mean compactness | 0.690 | 0.684 | 0.690 |
| neighbor pairs lost + gained | 11 + 13 | 8 + 10 | 11 + 13 |

## Not verified

- Whether more descents or a tighter stop test would remove the losses of the one-step change.
- A world map. Counties. Values of adhesion, strength and release other than those named.
- The sphere with the US flow result under five steps, which did not finish.
- Timings are single runs on one machine with 2 threads.
