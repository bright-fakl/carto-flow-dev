---
title: "Compaction: zero values, missed areas and long runs"
description: compact_coverage descends once more when a step ends on a changed mesh, survives a part without area and no longer treats the first mesh of zero regions differently; figures, measurements and the open point of targets far from the input areas.
kind: pr
pr: 548
url: https://github.com/bright-fakl/carto-flow/pull/548
topic: compaction
project: carto-flow
branch: fix/compaction-zero-values
base: main
date: 2027-01-01
related: compaction-merge-parts
---
Red is the input outline, blue the states with a target value of zero. Targets are the input areas with the listed
states set to zero, in EPSG:5070, all options off.

## Michigan, Virginia and Washington at zero

On `main`, 8 states miss their area by up to 0.67 %. A continuation step ended after a topology change without a
descent on the rebuilt mesh. The pull request adds that descent.

![Michigan, Virginia and Washington at zero](mvw.png)

## Michigan at zero

The first mesh now divides the rings of zero regions like all others. The result changes in detail, and the run takes
35 s instead of 98 s.

![Michigan at zero](mi.png)

## Full-size states at zero

The other sets (Florida; Louisiana, Florida; Vermont, New Hampshire, Maine; Delaware, Maryland, New Jersey;
Montana; District of Columbia, Rhode Island, Delaware) also have no state off with the pull request.

Single runs; they vary by tens of seconds.

| zero states | off by more than 0.1 %: 7523a30 / main / pull request | time (s): 7523a30 / main / pull request |
|---|---|---|
| Michigan | 0 / 0 / 0 | 31 / 98 / 35 |
| Michigan, Virginia, Washington | 0 / 8 / 0 | 45 / 62 / 117 |
| the same, ESRI:102008 | 0 / 0 / 0 | 74 / 459 / 60 |
| Michigan, Maine | 5 / 0 / 0 | 76 / 65 / 179 |
| Rhode Island, Massachusetts, New York, Washington | 0 / 0 / 0 | 45 / 41 / 54 |
| California, Texas | 0 / 0 / 0 | 95 / 100 / 121 |
| Kansas, Nebraska, Colorado | 45 / 0 / 0 | 332 / 31 / 29 |

## Compaction after a flow cartogram with zero values

12 sets of zero states, both target choices. No region with a target is off by more than 0.1 % with the pull request,
except one region (0.13 %) for Florida with default targets, as on `main`. Four states (Rhode Island, Massachusetts,
New York, Washington) with `target_areas="value"`: 43 s on `main`, 73 s here (single runs, two at once).

## Maps without zero values

Identical geometries to `main` for US states (also with merging, removal, the sphere and value targets), Florida
counties, Canada, South America, Europe and the world. For population targets on the contiguous states the result
differs: the largest area error is 0.73 % on `main` and 0 here (934 s and 860 s).

## What to judge

- **Slower cases.** Michigan, Virginia, Washington in EPSG:5070 and Michigan, Maine take about twice as long as on
  `main` and on 7523a30.
- **Kept rule.** The area step holds zero regions at their area before it gives up. A zero region has no area to
  reach. Without the rule, Kansas, Nebraska and Colorado at zero leaves 45 states off by up to 22 %.
- **Not solved: targets far from the input areas.** Runs take many minutes and can miss areas widely, with or
  without zero values (table below).

## Population targets, 51 states with Alaska, Hawaii and Puerto Rico

Single runs, several at once.

| run | time (s) | states off by more than 1 % |
|---|---|---|
| Michigan, Hawaii, Maine at zero, 7523a30 | `ZeroDivisionError` after about 60 | |
| the same, main | no result within 590 | |
| the same, pull request | 1629 | 0 |
| no zero values, 7523a30 | 542 | 3 (worst 14 %) |
| no zero values, main | 539 | 24 (worst 99 %) |
| no zero values, pull request | 913 | 36 (worst 100 %) |

The runs without zero values are unstable: `main` is already far from 7523a30, and the pull request, which differs
from `main` from its first added descent on, is further off.
