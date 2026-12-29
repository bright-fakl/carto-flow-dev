---
title: "Compaction: the coast pull along the whole coast"
description: compact_coverage measures the distance of the coast from the input outline along the whole coast, so long runs no longer leave straight lines across bays; figures, numbers, coast_weight.
kind: pr
pr: 541
url: https://github.com/bright-fakl/carto-flow/pull/541
topic: compaction
project: carto-flow
branch: fix/compaction-coast-pull
base: main
date: 2026-12-29
related: compaction-design-review, compaction-memory-fix-520
---
In the figures, "before" is `main`, "after" is the pull request, red is the input outline and a blue frame marks a zoom. Distances are in mesh spacings (1/20 of the square root of the mean region area).

## Cause

The pull of the coast toward the input outline was a mean over the mesh vertices. A straight line between two distant vertices was not measured. The descent lowered the pull by sliding vertices away from the places where the coast had moved, and a longer run made the coast worse.

## Fix

- The squared distance is integrated along the coast edges, with Simpson's rule on start, middle and end of each edge. It is divided by the total boundary length, so that `coast_weight` keeps its scale.
- An edge longer than 1.5 spacings is measured in several stretches. The number is updated between solver steps and only grows. With three points on every edge regardless of length, a long run still slid vertices until edges of up to 26 spacings passed between the measured points.
- The search for nearby outline segments takes its search radius from the previous candidates instead of a new nearest-neighbor query. The results are the same.
- The solver, the stop rule and the default `coast_weight` of 30 are unchanged.

## Long runs

"Long run" tightens both stop tests and allows 20,000 steps per descent. Blue dots are vertices.

![South America, vertices at a usual stop and a long run](long-run.png)

![US states at strength 1, usual stop and long run](long-run-s1.png)

Root-mean-square distance of the result coast from the input coast, measured densely along the result coast:

| input | before, usual stop | before, long run | after, usual stop | after, long run |
|---|---|---|---|---|
| US states | 0.38 | 0.49 | 0.37 | 0.38 |
| US states, strength 1 | 1.18 | 1.21 | 0.74 | 0.73 |
| South America | 0.52 | 1.21 | 0.48 | 0.52 |
| South America, strength 1 | 3.16 | 3.26 | 1.56 | 1.56 |
| South America on the sphere | 0.82 | 1.31 | 0.49 | 0.50 |
| Norway | 1.11 | 0.91 | 0.70 | 0.71 |

Long runs also need fewer steps after the change in all six cases, because vertices no longer keep sliding (South America on the sphere: 102,000 before, 33,000 after).

## Usual stop

| input | coast distance, before to after | 99th percentile | run time |
|---|---|---|---|
| US states | 0.38 to 0.37 | 1.4 to 1.4 | about 5 s both |
| US states, strength 1 | 1.18 to 0.74 | 4.9 to 3.1 | 11 to 9 s |
| 432 congressional districts | 0.42 to 0.43 | 1.7 to 1.7 | 46 to 52 s (mean of four) |
| 432 congressional districts, strength 1 | 1.46 to 0.82 | 6.8 to 3.3 | 101 to 91 s |
| 781 counties | 0.30 to 0.29 | 1.1 to 1.1 | 94 to 71 s |
| Europe | 0.75 to 0.57 | 2.7 to 1.8 | 5 to 4 s |
| Norway | 1.11 to 0.70 | 3.8 to 1.7 | 2 to 3 s |
| Canada | 0.81 to 0.49 | 3.5 to 1.6 | 5 to 5 s |

Run time varies with tiny changes of the input: the four district runs, with `strength` changed in the sixth digit or so, took 43 to 52 s before and 44 to 63 s after. The coast search costs about 1 s more on the districts; the rest of the difference is the number of descent steps. At the mean, 500 regions take about a minute on this machine (two threads), so the margin to that target is gone on slow runs. Peak memory is unchanged. In every run the output is valid, no region is empty and regions do not overlap.

## What changes in results

Every map with a coast changes. The median region differs from `main` in 1 to 5 % of its area at the default on the multi-region maps, in 11 to 33 % at strength 1 and with `target_areas`, and in 18 % (Canada) and 39 % (Norway) on single detailed countries. Neighbor pairs are unchanged except on the districts (1 pair at the default, 9 at strength 1), the counties (1) and US states with `target_areas` (1).

![US states, default strength](us-default.png)

![US states, strength 1](us-strength1.png)

![432 congressional districts](districts.png)

![432 congressional districts, strength 1](districts-strength1.png)

![781 counties; red is the input coast only](counties.png)

![South America, strength 1](south-america.png)

![Europe](europe.png)

![Europe, strength 1](europe-strength1.png)

![South America on the sphere](sphere.png)

![South America on the sphere, strength 1](sphere-strength1.png)

### Detailed coasts

![Norway](norway.png)

![Canada](canada.png)

Norway keeps its south coast much better. Its north end is pulled in further than before. The measure is one-sided, before and after: it measures the distance of the result coast from the input outline, not whether every part of the outline is still reached.

Hudson Bay is filled before and after.

## coast_weight

The same value now holds the coast about as before at the default strength, and more firmly at high strength.

| `coast_weight` | states, before | states, after | states s=1, before | states s=1, after | S. America, before | S. America, after | S. America s=1, before | S. America s=1, after |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.88 | 0.91 | 1.96 | 1.72 | 1.36 | 1.32 | 3.06 | 4.82 |
| 10 | 0.58 | 0.62 | 1.27 | 1.18 | 0.98 | 0.82 | 3.42 | 2.77 |
| 30 | 0.38 | 0.37 | 1.18 | 0.74 | 0.52 | 0.48 | 3.16 | 1.56 |
| 100 | 0.19 | 0.18 | 0.53 | 0.40 | 0.26 | 0.25 | 2.59 | 0.90 |
| 300 | 0.10 | 0.10 | 0.26 | 0.21 | 0.13 | 0.13 | 0.56 | 0.31 |

South America at strength 1 with weight 3 is farther from the input than before, and its coast is shorter. The integral is lowered both by moving the coast closer and by shortening the parts that are far away, and at a low weight tension adds to the second.

![US states at strength 1, several weights](coast-weight.png)

![South America at default strength, several weights](coast-weight-sa.png)

## Other places that use the coast

US states at strength 1 unless noted; coast distance before to after.

| setting | coast distance | note |
|---|---|---|
| `coast_floor=0.75` | 1.21 to 0.73 | |
| `coast_floor=0.75`, `coast_weight=0` | identical results | the coast term is off |
| `adhesion=-1` | 1.43 to 0.81 | same result with `allow_split` |
| `adhesion=1` | 1.48 to 0.75 | |
| `release=0.2` | 0.96 to 0.71 | |
| `target_areas`, default strength | 0.60 to 0.49 | |
| `target_areas` | 1.14 to 0.77 | |
| sphere, default strength | 0.82 to 0.49 | obstacles between landmasses are unaffected by the term |

![US states, adhesion -1](adhesion.png)

![US states with target areas, strength 1](target-areas.png)

## Pull toward the start positions

This pull is also a mean over the vertices. It does not have the same gap: each vertex has its own start position, and the displacement is linear along an edge, so it is largest at the vertices. A vertex cannot slide away from a displaced stretch for free. Comparing the mean over the vertices with the integral along the edges, usual stop and long run:

| input | at vertices | along edges |
|---|---|---|
| US states | 1.87, 1.91 | 1.88, 2.10 |
| South America | 3.01, 3.31 | 3.62, 3.78 |

The two stay close, so nothing was changed. If it were changed, the pull would be integrated along the edges in the same way.

## Open

- Run time at 500 regions is at the one-minute target rather than under it on some runs.
- The stop rule and solver are unchanged.
