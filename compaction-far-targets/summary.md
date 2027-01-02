---
title: "Compaction with target areas far from the input areas"
description: Why compact_coverage loses areas when a small region must grow a hundredfold, what was tried, and the recommended workflow (flow cartogram first, then compaction).
kind: exploration
topic: compaction
project: carto-flow
date: 2027-01-01
related: compaction-zero-values, compaction-merge-parts
status: led-to
closed: 2027-01-02 02:20
---
Study only; no library code changes. Test case: US states in EPSG:5070 with the latest population as target areas.
The District of Columbia must grow 117 times, Alaska shrink to 1/73. In the figures a red outline marks a region that
misses its area by more than 1 %.

## Recommendation

1. For target areas far from the input areas, run a flow cartogram with the same values first, repair the polygons
   and compact the result. It needs no new code and no new constant. Every area is met, every neighbor pair is kept on the test case (all but one on the random targets),
   the result is the same when the input is scaled by 1 &plusmn; 1e-9, and it takes seconds instead of minutes. The
   warning for a change of more than a factor of 1.5 and the documentation of `target_areas` should say so.
2. As a separate change to the library, ramp the target areas over the five continuation steps, as strength and border
   cost already are. Linear and geometric ramps give similar results; the linear one was faster. It removes the loss of areas for direct calls (0 to 3 states off instead of 24 to 35) without a new
   constant. The shapes are still worse than with the flow cartogram first, and it changes results for any call with
   `target_areas`.
3. Optionally, stop one stuck part from ending the area solve for all parts (hold that part at its area and continue).
   This addresses the defect itself; with the ramp it did not trigger on the test case.
4. Do not change the units of the pulls. Do not build the scaled reference now.
5. PR 548: merge as is. Its 36 states off against 24 on `main` is run instability.

![Candidates](pop_candidates.png)

![Northeast, each panel framed on the same states](pop_zoom_northeast.png)

## Cause of the loss of areas

The area solve (`solver._reach_areas`) moves all parts toward their targets together and gives up when the largest
relative error of any part stops falling. It then takes the areas reached so far as the targets of **all** parts. One
part that cannot move therefore ends the solve for the whole map, in that round and in every later round, and the
errors that topology changes and resampling introduce are no longer removed.

The stuck part is the District of Columbia. In the first step, on both `main` and 7523a30, its ring shrinks from
168 km&sup2; to about 7 km&sup2; while its target is 19,600 km&sup2;; boundaries come within meters of each other and
up to 24 of its 26 vertices are pinned. On 7523a30 the ring is next resampled to 4 vertices and then grows to its
target. On `main` the ring keeps about 28 vertices and stays stuck.

Two changes of PR 545 make the difference: the floor below which a detached part is not meshed, and the finer
spacing of small rings in every resampling (`mesh.resample_arcs`). With both reverted on `main`, the areas of all
regions and the vertex counts are identical to 7523a30 in every traced round (the first 5). Reverting only one of them
does not restore the result. The inside-out test of the resampled rings has no effect in the traced rounds.

Holding only the stuck part, as a prototype, leaves 1 state off after every round and 3 at the end.

## The result is unstable, on 7523a30 too

States off by more than 1 % for the input scaled by 1, 1 + 1e-9 and 1 - 1e-9:

| version | 1 | 1 + 1e-9 | 1 - 1e-9 |
|---|---|---|---|
| 7523a30 (before PR 545) | 3 | 39 | 13 |
| `main` (2083172) | 24 | 35 | 33 |
| PR 548 | 36 | 39 | 8 |
| ramp, geometric | 1 | 0 | 2 |
| ramp, linear | 1 | 3 | 1 |
| flow cartogram first | 0 | 0 | 0 |

The good result of 7523a30 depends on the District of Columbia getting unstuck by chance.

![Instability](pop_instability.png)

## Candidates

- **Pulls in units of max(target, input area).** Alone: no effect (36 states off). With the ramp: 0 off, within the
  spread of the ramp alone.
- **Scaled reference.** Each region's input outline is scaled to its target area about its centroid and moved to the
  region's current centroid in every round; coast and lost land of a region refer only to its own outline; a vertex
  shared by several regions is pulled to the mean of their positions. Alone it still fails (47 off). With the ramp it
  keeps shapes best of the direct methods, but the moving centroids let groups of states drift apart. It would need a
  decision on shared borders and much faster code.
- **Warped reference (flow cartogram first).** The pulls then refer to outlines that already have nearly the target
  areas. The flow cartogram alone leaves 6 states off by up to 9 %; compaction removes that and raises compactness.
- **Ramp.** At step k of 5 the targets are `A * (T / A)**(k / 5)` (geometric) or `A + k / 5 * (T - A)` (linear), with
  input area `A` and final target `T`. It is skipped when no area changes. Ten steps also gave no states off in the
  traced part of the run, but had not finished after 30 minutes and were stopped.

![Other candidates](pop_other.png)

## Measurements

Compactness: mean 4&pi;A/P&sup2; of the largest part of each region. Shape: mean overlap (intersection over union) of
the largest part with the input, both moved to one centroid and scaled to one area; in brackets the 10th percentile.
Neighbors: share of the input's adjacent pairs still adjacent / new pairs.

### Population targets

| method | off > 0.1 % | off > 1 % | worst | compactness | shape | neighbors |
|---|---|---|---|---|---|---|
| 7523a30 | 21 | 3 | 14 % | 0.44 | 0.50 (0.29) | 0.88 / 18 |
| `main` | 48 | 24 | 99 % | 0.47 | 0.48 (0.29) | 0.88 / 19 |
| PR 548 | 50 | 36 | 100 % | 0.48 | 0.48 (0.34) | 0.92 / 16 |
| hold the stuck part | 12 | 3 | 100 % | 0.45 | 0.47 (0.23) | 0.89 / 26 |
| pulls in max(target, input) | 49 | 36 | 100 % | 0.58 | 0.50 (0.19) | 0.83 / 22 |
| ramp, geometric | 18 | 1 | 3.3 % | 0.57 | 0.51 (0.27) | 0.73 / 27 |
| ramp, linear | 17 | 1 | 2.6 % | 0.43 | 0.47 (0.18) | 0.86 / 15 |
| ramp and pulls in max | 0 | 0 | 0.0 % | 0.60 | 0.54 (0.26) | 0.78 / 18 |
| scaled reference | 51 | 47 | 100 % | 0.43 | 0.55 (0.30) | 0.83 / 18 |
| scaled reference and ramp | 13 | 0 | 0.8 % | 0.55 | 0.59 (0.35) | 0.93 / 7 |
| flow cartogram alone | 29 | 6 | 9.0 % | 0.45 | 0.58 (0.39) | 1.00 / 0 |
| **flow cartogram, then compaction** | **0** | **0** | **0.0 %** | **0.63** | **0.60 (0.39)** | **1.00 / 0** |

Compactness of the ramp varies between 0.45 and 0.59 over the three scalings.

### Other target areas

Moderate: factors 0.57 to 2.0. Random: factors 0.04 to 6 (log-normal, seed 0).

| case | method | off > 0.1 % | off > 1 % | compactness | shape | neighbors |
|---|---|---|---|---|---|---|
| moderate | `main` | 0 | 0 | 0.70 | 0.68 | 0.97 / 3 |
| moderate | ramp, geometric | 0 | 0 | 0.75 | 0.70 | 0.93 / 8 |
| moderate | ramp, linear | 0 | 0 | 0.73 | 0.70 | 0.95 / 5 |
| moderate | scaled reference and ramp | 0 | 0 | 0.71 | 0.76 | 1.00 / 0 |
| moderate | flow first | 0 | 0 | 0.73 | 0.79 | 1.00 / 0 |
| random | `main` | 0 | 0 | 0.45 | 0.48 | 0.84 / 26 |
| random | ramp, geometric | 16 | 0 | 0.64 | 0.56 | 0.69 / 30 |
| random | ramp, linear | 26 | 1 | 0.53 | 0.53 | 0.79 / 24 |
| random | scaled reference and ramp | 23 | 1 | 0.56 | 0.61 | 0.96 / 4 |
| random | flow first | 0 | 0 | 0.60 | 0.58 | 0.99 / 1 |

`main` meets all areas in the random case: large factors alone do not cause the failure. The ramp leaves more regions
between 0.1 % and 1 % there. `main` on the moderate case, input scaled by 1 + 1e-9, changes single regions completely
while the measures stay about the same.

![Moderate change](moderate.png)

![Random targets](random_targets.png)

### Zero values

Four states at zero (targets otherwise the input areas), and flow cartogram with zeros, repair, compaction. No method
misses a sized region by more than 0.1 %: `main`, PR 548, both ramps, holding the stuck part, and flow first.

![Four states at zero](zeros.png)

![Flow cartogram with zeros, then compaction](flow_zeros.png)

### No area change

The ramp, holding the stuck part, PR 548 and the pulls in max(target, input) give geometries identical to `main`. The
scaled reference changes all regions (symmetric difference up to 11 % of a region).

### Run time

Seconds, one run at a time on the same machine with 2 threads. The flow-first time includes the flow cartogram.

| case | `main` | ramp, geometric | ramp, linear | flow first |
|---|---|---|---|---|
| population | 395 | 407 | 292 | 5 |
| moderate | 64 | 150 | 47 | 4 |

## Alaska alone

Alaska and a square that takes its area. Shrunk to 1/3, the scaled reference gives the most recognizable Alaska without
thin arms (shape 0.91, `main` 0.81, flow first 0.84). Shrunk to 1/80, every method leaves thin arms; this is also what
Alaska looks like in the full flow cartogram, which compaction does not repair.

![Alaska to 1/3](ak3.png)

![Alaska to 1/80](ak80.png)

## Not tested

- Maps other than US states, maps on the sphere, county maps.
- `merge_parts`, `min_part_area`, `coast_floor`, `adhesion` with any prototype.
- The prototypes are not written for merging. With the ramp or the stuck-part hold enabled, 177 compaction tests pass
  and 2 fail because of a shortcut in the prototype that carries input areas from one test to the next; both pass alone.
- Flow-first on inputs where the flow cartogram itself does not converge.
- Holding the stuck part: only the population, moderate, zero and no-change cases, no scaled inputs.
