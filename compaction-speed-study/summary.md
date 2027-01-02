---
title: "Compaction: where the run time goes and what would shorten it"
description: One descent step instead of five cuts run time by about a third (more on the largest map). A quasi-Newton solver needs about half the iterations and gives rounder results, but does not save time overall and is slower on large maps.
kind: exploration
topic: compaction
project: carto-flow
base: main
date: 2027-01-02
issue: 544
---
No pull request, no library change. Base: branch `fix/compaction-zero-warnings`. Prototypes are switches in a scratch
copy. Each time is one run on a warm cache with 2 threads; repeated runs vary by about 10 %.

## Short answer

- Time is spread out: the two coast distance terms, the crossing checks, the linear system and the mesh changes each
  take a fifth to a third, depending on the map.
- The cheapest large gain is to apply the requested strength at once instead of in five steps: run time × 0.66 over ten
  cases, × 0.37 on a map of 432 districts, with about the same shapes.
- A quasi-Newton solver (L-BFGS) reaches the current energy 1.4 to 4 times sooner within one descent. Run to its own
  stop it gives rounder maps and lower energy, but whole runs are not faster, and large maps are slower.
- Today a descent stops far from a minimum: between 5 and 90 % of its possible decrease is left.

![US (with Alaska), South America, Europe, flow cartogram results](flow.png)

![The same maps with their areas kept](area.png)

![Strength 1](strength1.png)

![432 congressional districts](large.png)

## 1. Where the time goes

Current code, strength 0.3. "US" in this table is the contiguous states.

| phase | US after flow cartogram (13 s) | Europe, area kept (8 s) | 432 districts, area kept (94 s) |
|---|---|---|---|
| distances to the original outline (coast and lost land) | 30 % | 42 % | 19 % |
| crossing checks (pair search, step test) | 15 % | 18 % | 20 % |
| linear system (factorize, solve, area projection) | 19 % | 23 % | 27 % |
| of which factorization | 8 % | 8 % | 13 % |
| mesh changes and setup (build, rebuild, releases, thin arms) | 20 % | 8 % | 26 % |
| output assembly (placing islands) | 9 % | 0 % | 2 % |
| other | 7 % | 9 % | 6 % |

About 22 % of all iterations are refused steps. Peak memory is 0.4 GB, and 0.6 GB for the districts.

## 2. Candidates

Totals over ten cases: US with Alaska, South America and Europe (flow result and area kept, strength 0.3), contiguous
US (both, and the flow result at strength 1), South America flow result at strength 1. Where "cases" is below ten, the
two US-with-Alaska runs or more are missing. Compactness is the mean over regions (higher is rounder); the change is
against the current code.

| candidate | cases | run time | iterations | compactness change | energy change | verdict |
|---|---|---|---|---|---|---|
| strength applied in one step | 10 | × 0.66 | × 0.57 | +0.010 | -0.4 % | take, after a visual check |
| island placement with a spatial index | 5 | × 0.94 | same | identical output | identical | take |
| L-BFGS, stop window 10 | 10 | × 1.06 | × 0.56 | +0.020 | -1.2 % | for quality, not speed |
| L-BFGS, current stop window 30 | 8 | × 1.67 | × 1.11 | +0.017 | -0.5 % | no |
| both: one step and L-BFGS | 8 | × 0.59 | × 0.24 | +0.009 | +0.1 % (up to +3.6 %) | not yet |
| step length from the last two steps (Barzilai-Borwein) | 8 | × 0.87 | × 0.74 | -0.005 | +0.1 % | no |
| current solver, stop window 10 | 8 | × 0.57 | × 0.34 | -0.019 | +1.4 % | no: only stops earlier |
| factorization reused for 10 steps instead of 5 | 3 | × 0.91 | same | +0.001 | +0.0 % | within timing noise |

All outputs are valid polygons, and all area errors stay below 0.06 %. The current code warns that it stopped early on
both contiguous US cases at strength 0.3; with one step or with L-BFGS (window 10) these two warnings do not appear.
On the zero-target case L-BFGS with the current stop window also stalled twice and took six times as long as now.

Per case (run time, mean compactness):

| case | now | one step | L-BFGS, window 10 |
|---|---|---|---|
| US with Alaska, flow result | 21 s, 0.562 | 12 s, 0.570 | 29 s, 0.620 |
| US with Alaska, area kept | 20 s, 0.618 | 14 s, 0.628 | 22 s, 0.634 |
| US contiguous, flow result | 13 s, 0.583 | 7 s, 0.587 | 12 s, 0.601 |
| US contiguous, area kept | 10 s, 0.638 | 5 s, 0.644 | 8 s, 0.657 |
| South America, flow result | 1.9 s, 0.667 | 1.1 s, 0.674 | 1.5 s, 0.680 |
| South America, area kept | 1.8 s, 0.728 | 1.3 s, 0.729 | 1.0 s, 0.729 |
| Europe, flow result | 9 s, 0.671 | 4 s, 0.675 | 8 s, 0.691 |
| Europe, area kept | 9 s, 0.697 | 5 s, 0.703 | 6 s, 0.704 |
| US contiguous, flow result, strength 1 | 17 s, 0.654 | 17 s, 0.688 | 21 s, 0.686 |
| South America, flow result, strength 1 | 3.6 s, 0.737 | 3.6 s, 0.758 | 3.3 s, 0.758 |
| 432 districts, area kept | 95 s, 0.688 | 35 s, 0.682 | 111 s, 0.711 |
| US flow result with three states at target zero | 24 s, 0.559 | not run | 43 s, 0.584 |

### One step instead of five

The current code raises strength and border cost in five steps, each with its own descents and mesh changes. The
prototype makes one step.

What gets worse:

- The results differ (the typical region of the districts map by 2 % of its area).
- At strength 1 on the US states more neighbor pairs change: 6 lost and 6 new, against 3 and 3.
- The 432 districts are slightly less round (0.682 against 0.688, energy 0.7 % higher).
- At strength 1 no time is saved.
- Borders that were split to avoid crossings are no longer evened out between steps. No case showed an effect.

### L-BFGS

The prototype keeps the last 10 step pairs and uses the current smoothing metric with its area constraints as the
starting matrix. Steps, area projection and crossing checks are unchanged. The pairs hold the gradient change of the
energy minus that of the area constraints.

![Energy against time within one descent](convergence.png)

With the current stop test (energy fall over the last 30 steps) it keeps finding improvement and runs longer. The
stop window of 10, equal to the number of pairs, is one changed constant, chosen once and not tuned.

What gets worse:

- Slower on the larger maps: 432 districts +17 %, US with Alaska (flow result) +40 %, zero-target case +80 %.
- One iteration costs more, up to twice on the districts. Longer steps make the cached lists of nearby features and
  nearest outline segments go out of date more often: the outline distance took 28 s instead of 18 s, and the
  crossing pair search 17 s instead of 10 s.
- More neighbor pairs change: 5 lost and 5 new on the US with Alaska flow result (none now), 7 and 8 at strength 1.
- Refused steps are as frequent as now (22 %).

### Spread between runs perturbed by 1e-12

Four runs per case, coast weight changed by 0 to 3 parts in 10^12. Difference per region: area of the symmetric
difference relative to the region.

| flow result case | worst region now | worst region L-BFGS | typical region now | typical region L-BFGS |
|---|---|---|---|---|
| South America | 4 % | 7 % | 0.1 % | 2.5 % |
| Europe | 16 % | 6 % | 1.8 % | 1.1 % |
| US contiguous | 6 % | 100 % | 1.6 % | 3.2 % |
| US contiguous, strength 1 | 111 % | 54 % | 26 % | 12 % |

L-BFGS does not remove the sensitivity. It helps where the spread was large and adds to it where it was small. The
100 % is the District of Columbia, a small region that ends in a different place. The compactness range over the four
runs narrows at strength 1 (0.638 to 0.682 now, 0.684 to 0.686 with L-BFGS).

## 3. Recommended order

| order | change | size | expected gain |
|---|---|---|---|
| 1 | Find the other regions with a spatial index when placing islands, instead of a union of all regions | about 10 lines | about 1 s on the US states (5 to 10 %); output unchanged |
| 2 | Apply strength and border cost in one step | removes about 10 lines | run time × 0.66, × 0.37 on 432 districts; results change |
| 3 | Measure lost land only near the changed edges when a release is tried (not prototyped) | medium | at most 8 % on the districts |
| 4 | Move the crossing search and spacing of resampled borders out of Python loops (not prototyped) | medium | at most 10 % on the districts |
| 5 | L-BFGS with a stop window of 10 | about 100 lines | rounder maps and lower energy at about the same total time; do it after reducing the cost of cache rebuilds |

## Not verified

- One step: not tried on `merge_parts`, `min_part_area`, `adhesion`, `coast_floor`, the sphere, or inputs other than
  the ones above; not tried for the spread between perturbed runs.
- Not tried: Newton steps, borders at their release length held as constraints, a sufficient-decrease line search,
  a different stop test than the two windows.
- The island placement change was compared on five cases.
- Timings are single runs on one machine. Energies of different solvers are compared on the final mesh of each run,
  which can differ after different mesh changes.
- The zero-target energies are not comparable and are left out of the totals.
