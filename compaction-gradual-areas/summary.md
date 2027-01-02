---
title: "Compaction: gradual area targets and stuck parts"
description: compact_coverage spreads a requested area change over its five steps and no longer lets one stuck part end the area correction for all parts; tables, before and after figures, run times and what is still wrong.
kind: pr
pr: 549
url: https://github.com/bright-fakl/carto-flow/pull/549
topic: compaction
project: carto-flow
branch: fix/compaction-gradual-areas
base: main
date: 2027-01-01
related: compaction-far-targets, compaction-zero-values
---
## Changes

1. With `target_areas`, the area target at step *t* is `A + t * (T - A)` (input area `A`, requested area `T`), as
   strength and border cost already are. Before, the whole change was requested from the first step. A region with
   target zero is asked to shrink from the first step on, as before.
2. When the area solve stalls, only the stuck parts keep the area they have: those whose area moved, over the last
   40 solver steps, by less than 2 % of the change they still need (the part with the largest error if there is
   none). The steps continue for the other parts. Before, every part kept the area it had.

`main` is 779fac1. In the figures a red outline marks a region that misses its area by more than 1 %.

## Cut-outs of the failing case

Named states with the area targets of the full population map; a square far away takes the area they give up.
"ramp only" is change 1 without change 2.

| case | version | off > 1 % | worst | compactness | time |
|---|---|---|---|---|---|
| DC and 6 neighbors | main | 1 / 7 | 100 % | 0.48 | 11 s |
| | ramp only | 0 / 7 | 0.0 % | 0.44 | 14 s |
| | this change | 0 / 7 | 0.0 % | 0.44 | 11 s |
| DC, neighbors, New England, New York | main | 14 / 14 | 190 % | 0.41 | 36 s |
| | ramp only | 3 / 14 | 81 % | 0.46 | 33 s |
| | this change | 6 / 14 | 34 % | 0.50 | 25 s |
| DC, neighbors, Plains states | main | 2 / 15 | 100 % | 0.25 | 27 s |
| | ramp only | 0 / 15 | 0.0 % | 0.33 | 22 s |
| | this change | 0 / 15 | 0.0 % | 0.33 | 21 s |

On the 14 state cut-out, change 2 lowers the largest error and leaves more regions off. This is not solved.

![DC and neighbors](cut_dc.png)

![Eastern cut-out](cut_east.png)

## Full maps

US states in EPSG:5070, one run each.

Compactness: mean 4&pi;A/P&sup2; of the largest part of each region. Shape: mean overlap (intersection over union)
of the largest part with the input, moved to one centroid and scaled to one area. Neighbors: share of the input's
adjacent pairs still adjacent / new pairs.

| targets | version | off > 0.1 % | off > 1 % | worst | compactness | shape | neighbors | time |
|---|---|---|---|---|---|---|---|---|
| population | main | 50 | 36 / 51 | 100 % | 0.48 | 0.48 | 0.92 / 16 | 1075 s |
| | this change | 0 | 0 / 51 | 0.0 % | 0.57 | 0.53 | 0.78 / 32 | 1102 s |
| moderate | main | 0 | 0 / 51 | 0.0 % | 0.70 | 0.68 | 0.97 / 3 | 176 s |
| | this change | 0 | 0 / 51 | 0.0 % | 0.72 | 0.71 | 0.96 / 4 | 59 s |
| four states at zero | main | 0 | 0 / 45 | 0.0 % | 0.67 | 0.75 | 1.00 / 1 | 77 s |
| | this change | 0 | 0 / 45 | 0.0 % | 0.68 | 0.75 | 1.00 / 1 | 30 s |
| flow cartogram with zeros first | main | 0 | 0 / 45 | 0.0 % | 0.66 | 0.80 | 1.00 / 2 | 105 s |
| | this change | 0 | 0 / 45 | 0.0 % | 0.67 | 0.80 | 1.00 / 2 | 73 s |
| input areas | main | 0 | 0 / 51 | 0.0 % | 0.72 | 0.84 | 1.00 / 0 | 7 s |
| | this change | 0 | 0 / 51 | 0.0 % | 0.72 | 0.84 | 1.00 / 0 | 13 s |

Times were measured with other programs running on the machine and differ by tens of percent between runs.

### Population targets

All areas are met. The shapes are far from the input, more neighbor pairs change than on `main`, and the result has
thin threads. Overlapping area falls from 1.6 % of the map on `main` to 0.4 %; it is not zero. A flow cartogram first
remains the better way to large area changes.

![Population targets](population.png)

![Population targets, Northeast, both results framed on the same states](population_northeast.png)

### Moderate changes (factors 0.57 to 2)

All areas are met before and after. Every region changes. New York and Pennsylvania get a long pointed extension
toward the north that `main` does not have.

![Moderate change](moderate.png)

![Moderate change, Northeast](moderate_northeast.png)

## Maps that keep their areas

Geometries are identical to `main` without `target_areas`: US states, US census states, South America, Europe,
Africa, the world in Equal Earth and the world on the sphere.

## Not tested

- The population map with the input scaled by 1 &plusmn; 1e-9: whether the run is now stable is not shown for this
  code. The study of far targets found 0 to 3 states off for a linear ramp.
- Area changes on the sphere, county maps, `merge_parts`, `min_part_area` and `coast_floor` together with
  `target_areas`.
