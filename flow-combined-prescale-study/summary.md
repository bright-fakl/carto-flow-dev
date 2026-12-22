---
title: "Scaling groups of regions: contact check, blended velocities, and one combined loop"
description: Tests of how to keep the flow cartogram from drawing isolated land into threads, ending in a component scaling mode and its evaluation (tests 39 to 48), and outlines in the density field as an alternative (tests 49 to 60), a flow in a conformal projection (test 61), the isotropy of sphere mode (test 62), its speed against flat maps (test 63), outlines against the scaling field in sphere mode (test 64), what a density cannot carry of that field (test 65), and one fit of the landmasses' motions in place of push and riding along (test 66), and the fit on the test shapes with a blend width the grid can resolve (test 67), the thread across the Bering Strait (test 68), a scaling per region on top of the fit (test 69), the fit weighted by coast length (test 70), the growth factor averaged over area (test 71), and the fit on flat maps (test 72). Look at the world map at three grids and at the interlocking combs.
kind: exploration
topic: flow
project: carto-flow
issue: 135, 272
related: flow-prescale-study, flow-designed-density-study, component-flow-module-pr, component-flow-enable-pr
date: 2026-12-13 16:00
after: scratch prototypes on carto-flow main; the library is unchanged
inputs: load_world() in Mollweide and load_us_census(contiguous_only=False) in US National Atlas Equal Area, prepared as in flow-prescale-study; US counties; synthetic and degenerate cases. MorphOptions defaults unless stated.
status: led-to
closed: 2026-12-22 00:01
---

## Question

The flow morph draws isolated land (Antarctica, Greenland, Alaska) into threads. Scaling each group of touching
regions before or during the morph avoids that. How should groups be moved so that they keep their shapes, do not
overlap, and do not need an expensive solver?

## Terms

- **Group:** regions that touch each other, directly or through others. A group is scaled as one.
- **Rigid pre-scaling with contact check:** each group moves as a whole (scaling and drift) before the morph. The
  check finds coasts of different groups that are about to meet and slows or shifts those groups. This is the
  prototype of `flow-prescale-study`.
- **Blended velocities:** every vertex follows a weighted mix of all groups' scaling fields. The weight of a group
  falls off with the distance to it, over the **blending distance** (a fraction of the square root of the land
  area; 0.02 is about 240 km on the world map).
- **Push:** a light step added to blending that looks at every fourth coast point and shifts whole groups apart
  where they are closing in.
- **Combined loop:** group scaling and the morph's own velocity field in one loop, without a separate pre-scaling.

## Summary of the tests

| Test | Question | Conclusion |
|---|---|---|
| 1 | What does pre-scaling cost on the US map? | seconds, against 0.2 s for the morph; nearly all avoidable |
| 2 | Is the contact check needed for rigid groups? | yes; limiting its search distance keeps the results |
| 3 | Can blending replace the check? | no overlaps, but close groups are squashed |
| 4 | Does a push undo the squashing? | largely on the world map |
| 5 | How fast can both versions get? | rigid 0.4 s (US) and 2.7 s (world), blended 1.2 s and 3.6 s |
| 6 | Does the check always find a solution? | no; a one-line change makes it |
| 7 | Why does blending destroy interlocking shapes? | facing coasts get different velocities and the area must still be reached |
| 8 | Does one combined loop work? | yes on real maps, no on the synthetic tests |
| 9 | Does turning conflicting scaling down help? | yes; Greenland remains a problem |
| 10 | Is a Gaussian drop-off better than the power law? | about the same at equal reach; a wider one is worse |

## Test 1: run time of pre-scaling on the US map

**Hypothesis.** Pre-scaling costs little compared with the morph, since only a few large groups are involved.

**Test.** US states with Alaska, Hawaii and Puerto Rico, three runs each, after a warm-up run. `time_us.py`.

**Result.**

| | Pre-scaling | Morph | Morph iterations |
|---|---|---|---|
| No pre-scaling | none | about 0.6 s | 168 |
| Today's `prescale_components` | 0.04 s | not re-timed | 58 |
| Rigid with contact check | 3.8 s | 0.2 s | 58 |

About 3.2 s of the 3.8 s is the search for the nearest other coast: 49,000 boundary points at each of 30 steps,
with no distance limit.

**Conclusion.** Rejected as built. The cost comes from the implementation, not from the method (see tests 2 and 5).
The statement in `flow-prescale-study` that US pre-scaling takes under 1 s without test points was wrong and has
been corrected there.

## Test 2: is the contact check needed?

**Hypothesis.** Rigid groups overlap without the check.

**Test.** The same pre-scaling with the check switched off, and with its search limited to nearby coasts.
`nocheck.py`, `cutoff.py`.

**Result.** Overlap at the end of the morph, as a share of the land area:

| | With check | Without check |
|---|---|---|
| US states | none | none |
| World | none | 64.6%, 22 pairs |
| Island in a bay | none | 0.9% |
| Island inside a ring | none | 1.8% |
| Interlocking combs | none | 2.9% |
| Two squares 0.01 apart | 0.2% | 14% |

On the world map, without the check the morph stalls with a worst area error of 4,900% (17% with it). Limiting the
search distance gave identical results in every case and took the US from 3.8 s to 0.9 s.

**Conclusion.** Confirmed. The protection against overlap comes from the check, not from the flow. The check does
not need to search the whole map.

## Test 3: blending the land velocities, no check

**Hypothesis.** If land vertices follow the blended field, approaching coasts get similar velocities and cannot
cross, at an acceptable cost in shape.

**Test.** Blending distances 0.005, 0.02 and 0.08, no check. `run.py`, `fig_blend.py`.

**Result.**

| | Rigid with check | Blended 0.02 | Blended 0.08 |
|---|---|---|---|
| World: overlap at end | none | none | none |
| World: worst / mean area error | 17% / 1.4% | 38% / 2.3% | 736% / 5% |
| World: morph outcome | used all 500 iterations | stalled | stalled |

At 0.005 the world and two synthetic tests had overlaps. The US result is identical to the rigid one: its groups
are too far apart to influence each other.

![World map with rigid groups and with blended velocities at two distances](world_blend.png)

**Conclusion.** Partly rejected. No overlap at a suitable distance, but blending only averages velocities where
coasts approach and never moves groups apart, so Taiwan, Japan and Greenland are badly deformed.

The synthetic tests looked fine by area error and overlap, and were reported as such at the time. Their shapes had
not been checked, and test 5 shows that the combs were destroyed.

## Test 4: adding a push

**Hypothesis.** A cheap push that shifts whole groups apart counters the squashing. It does not need to be exact,
because blending already prevents overlap.

**Test.** Blended with push at 0.01 and 0.02. `run_push.py`, `fig_push.py`.

**Result.**

| World | Worst / mean area error | Overlap |
|---|---|---|
| Rigid with check | 17% / 1.4% | none |
| Blended, no push, 0.02 | 38% / 2.3% | none |
| Blended with push, 0.01 | 14% / 1.1% | none |
| Blended with push, 0.02 | 13% / 1.6% | none |

The push takes 1.5 s on the world and 0.3 s on the US.

![World map with and without the push, and country shapes](world_push.png)

**Conclusion.** Confirmed for the world map: Japan and Taiwan become recognizable. Greenland stays deformed and a
tip of Japan is stretched into a hair. A group hemmed in on several sides cannot be freed by shifting it.

## Test 5: optimizing both versions

**Hypothesis.** Both can be made several times faster without changing their results.

**Test.** Speed-ups added one at a time. `bench.py`, `fig_optimized.py`.

**Result.**

| Pre-scaling time | Rigid with check | Blended with push |
|---|---|---|
| US, before / after | 3.8 s / 0.4 s | 10.6 s / 1.2 s |
| World, before / after | 12.9 s / 2.7 s | 29.7 s / 3.6 s |
| World: worst / mean area error after the morph | 17% / 1.4% | 10% / 1.6% |

| Speed-up | Effect |
|---|---|
| Rigid: limit the search, searching farther when coasts move fast | the gain above; identical results on US and world |
| Rigid: reuse the search trees in each group's frame | small gain; the check then failed on the two nearly touching squares |
| Blended: ignore far groups, move shared border points once | the gain above; results change slightly |
| Fewer steps | changed results (rigid); overlaps with coarser points (blended) |
| Coarser coast points | check failed on the world (rigid); overlaps (blended) |
| Multiple threads | no gain |

![Optimized versions: world map, country shapes and interlocking combs](final.png)

**Conclusion.** Confirmed for speed. The blended version is ruled out as a pre-scaling: it destroys the
interlocking combs. The rigid version is faster and keeps every group's outline.

## Test 6: does the contact check always find a solution?

**Hypothesis.** The check can always satisfy its constraints, because standing still is allowed.

**Test.** Interlocking combs with equal gaps on both sides of every tooth, from 0.1 down to 0.003. The check places
points along each coast and requires neighboring groups to stay at least one point spacing apart (0.03 here; 0.25%
of the square root of the land area, about 30 km on the world map). `combs.py`, `chk.py`, `fig_combs.py`.

**Result.**

| Gap | Current check | With the change |
|---|---|---|
| 0.1 | solves | solves |
| 0.03, 0.02, 0.01 | error: constraints are infeasible | solves, no overlap |
| 0.003 | solves (the combs count as touching and form one group) | solves |

![Interlocking combs: the earlier case and a tighter one](combs.png)

**Conclusion.** Rejected. A pair that starts closer than one spacing must be pushed apart, which is impossible when
the neighbor is on both sides. Requiring only that such a pair gets no closer makes standing still a solution.
Applied everywhere, that change raises the world's worst area error from 17% to 30%, so it should be used only when
the strict constraints have no solution (not run in that combined form). The solver can still fail numerically in
principle; an implementation should then hold the groups still for that step.

## Test 7: why blending destroys the combs

**Hypothesis.** Where the two combs' scaling fields conflict they cancel, and the result is harmless.

**Test.** The combs traced step by step, with and without push, at three blending distances. `trace.py`,
`fig_trace.py`, `fig_fields.py`.

**Result.** The lower comb should grow to 1.7 times its width and the upper shrink to 0.55 times. The teeth
alternate, and under a continuous field they cannot pass each other. At a point in the outermost right gap:

| | Horizontal | Vertical |
|---|---|---|
| Lower comb (grows about its center at height 2.5) | 2.4 outward | 0.6 up |
| Upper comb (shrinks about its center at height 5.1) | 2.2 inward | 0.9 up |
| Weighted average (both weights 0.91) | 0.07 outward | 0.75 up |

All field figures share one arrow scale, so equal velocities have equal arrow lengths, and every panel has a
reference arrow of velocity 2. The crosses mark the center each comb scales about. A scaling field grows with the
distance from that center: at the bottom edge, 6 units below the upper comb's center and 3.4 below the lower
one's, the upper comb's own field (3.6) is nearly twice the lower comb's (1.9).

The fields of the two combs, each times its weight, and their average and sum:

![Scaling fields of the two combs, weighted fields, average and sum](fields_combs.png)

Around one tooth, across the narrow gaps (0.1) and the wide gaps (0.3), the field turns from one comb's velocity to
the other's:

![The same fields around one tooth](fields_tooth.png)

Each comb is a group of one region, so in the combined loop of test 8 the morph field within a group is zero here and
only the blended scaling moves the vertices:

![What moves the vertices in one iteration, and the normal morph field](fields_loop.png)

![Blended pre-scaling of the combs, step by step](trace.png)

Averaging the two full fields, without any drop-off, cancels the two rates (+0.55 and -0.60) almost completely and
leaves a nearly uniform drift upward, which would move both combs without deforming them. With a Gaussian drop-off,
each field is nearly gone on the other comb, so little is left to cancel there.

![Full fields, Gaussian-localized fields, and the plain average of each pair](fields_simple.png)

**Conclusion.** Rejected. The fields cancel only horizontally, and fully only at zero distance: each coast gives its
own group more weight than the other. Each tooth has a narrow gap on one side and a wide one on the other, so one
face is largely cancelled and the other moves freely. The free parts keep scaling until the group reaches its
target area, so the area errors look good while the shapes are ruined. It fails with and without push.

For interlocked combs the best a pre-scaling can do is nothing, leaving the resizing to the morph. Backing the upper
comb out would keep both shapes, at the price of the arrangement.

## Test 8: one combined loop without a contact check

**Hypothesis.** The blended scaling and the morph's velocity field can run in one loop, with the morph only moving
area between the regions of a group. Extreme thinning then disappears without a contact check.

**Test.** `combined.py`, run by `run_comb.py` and `push_long.py`, drawn by `fig_combined.py`. Blending distance
0.02, morph field recomputed every 3 iterations.

**Result.**

| World | Morph only | Pre-scale, then morph | Combined | Combined with push |
|---|---|---|---|---|
| Worst / mean area error | 5,840% / 8.6% | 9% / 1.4% | 9% / 1.9% | 10% / 3.1% |
| Iterations to converge | not converged | 405 | 494 | 675 |
| Time | 0.4 s | 3.8 s | 16 s | 18 s |
| Overlap | none | none | none | none |

The pre-scale column uses the optimized rigid version on input densified for this test. On the US the combined loop
converges with the same shapes as pre-scaling then morphing, in 2.1 s against 0.7 s.

![Morph only, pre-scaling then morph, and the combined loop with and without push](combined2.png)

The Alaska panel of the push column is empty because the push was run on the world only.

**Conclusion.** Partly confirmed. Antarctica, Greenland, Australia and Alaska are no longer drawn into threads.
Without push, neighbors squash each other. Russia is thin in every version because it is part of the large group.
The four synthetic tests do not converge (mean area error 3-7%) and the combs are ruined. With the morph's usual
recomputation every 10 iterations the world did not converge.

## Test 9: turning conflicting scaling down

**Hypothesis.** If a group's scaling is turned down where it conflicts with its neighbors', and the regular morph
takes over that group's size, the conflicting cases behave like the plain morph.

**Test.** For each group, the share of its own scaling is reduced by how far the blended field differs from its own
field. The morph's reference density moves from the group's mean to the map's mean by the same share. Two strengths:
a group is turned off completely at a relative difference of 0.25 or 0.5. `gated.py`, `run_gated.py`,
`fig_gated.py`.

**Result.**

| World | Worst / mean area error | Iterations | Time |
|---|---|---|---|
| Pre-scale, then morph | 9% / 1.4% | 405 | 3.8 s |
| Combined, full scaling | 9% / 1.9% | 494 | 16 s |
| Combined, turned down (0.25) | 10% / 0.9% | 631 | 84 s |
| Combined, turned down (0.5) | 13% / 0.9% | not converged at 700 | 75 s |

All four synthetic tests converge without overlap, and the combs come out as with the plain morph. The US is
unchanged because no group is turned down.

![Combined loop with scaling turned down at two strengths](gated.png)

**Conclusion.** Confirmed, with one trade-off. Japan and Taiwan are much better than with full scaling. Greenland
is turned down so far at 0.25 that the morph thins it again, and at 0.5 it keeps its bulk but is widened.

## Test 10: a Gaussian drop-off

**Hypothesis.** A Gaussian localizes each group's field better than the power law used so far.

**Test.** In the combined loop, the weight `(l^2 / (d^2 + l^2))^2` (`d`: distance to the group's coast, `l`: blending
distance) is replaced by `exp(-(d / s)^2)`, with `s` chosen so that both fall to one half at the same distance
(`s = 0.77 l`), and with twice that. Full scaling, and turned down as in test 9 (0.25). `gauss.py`, `run_gauss.py`.

| Weight at distance | l | 2 l | 3 l | 10 l |
|---|---|---|---|---|
| Power law | 0.25 | 0.04 | 0.01 | 0.0001 |
| Gaussian, `s = 0.77 l` | 0.19 | 0.001 | 0.0000003 | 0 |

**Result.**

| World | Worst / mean area error | Iterations |
|---|---|---|
| Power law | 9% / 1.9% | 494 |
| Gaussian | 10% / 2.3% | 508 |
| Gaussian, twice as wide | 14% / 1.9% | not converged at 700 |
| Power law, turned down | 10% / 0.9% | 631 |
| Gaussian, turned down | 10% / 0.8% | 673 |
| Gaussian twice as wide, turned down | 439% / 3.0% | not converged at 700 |

The US and the synthetic tests behave much as before; the combs still need the scaling turned down. Country shapes
are similar. With the wider Gaussian, turned down, Greenland loses its shape.

The comb fields with both drop-offs, whole and around one tooth:

![Comb fields with the power-law and the Gaussian drop-off](fields_gauss.png)

![The same around one tooth](fields_gauss_tooth.png)

On the combs the two are nearly the same: across the gaps of 0.1 and 0.3 the Gaussian's weights are close to the
power law's, and differ mainly farther out, where both are small.

**Conclusion.** Not confirmed: no clear gain in results. The Gaussian does decay far faster, so a much shorter search
radius than the 30 blending distances used here should be possible, which would make it faster. That was not
measured.

## Test 11: wider Gaussian drop-off

**Hypothesis.** The drop-off is too steep for the two combs' fields to cancel.

**Test.** Gaussian widths 1, 3, 6 and 12 times that of test 10, in the combined loop.
The weight is exp(-(d/s)^2) at distance d from a group's coast. Width x1 is s = 0.0155 times the square root of the
total land area: 188 km on the world map, 47 km on the US, 0.18 on the combs (gaps 0.1 to 0.3).

**Result.** The fields cancel more as the width grows. On the combs with full scaling, the teeth keep much more of their
width, but the lower base balloons: each comb must still reach its area, and the resizing goes into the parts far from
the other comb. With turning down, the width hardly matters on the combs. World map at width 3: not converged (max error
over 400%).

![Comb fields at four Gaussian widths](fields_widths.png)

![Combs after the combined loop at each width](widths_combs.png)

**Conclusion.** Partly confirmed: wider drop-offs cancel more, but cancellation alone leaves the area to go elsewhere.

## Test 12: the whole-map morph field and the scaling fields, simply combined, in one unit

**Hypothesis.** Where the scaling fields cancel, the morph field takes over if both are added, without turning down,
and the two velocities are measured on the same scale.

**Test.** The morph field uses the whole map (not only within each group). In the loop of the earlier tests its step is
rescaled to a fixed fraction of a grid cell, so its size relative to the scaling fields is arbitrary. Here the solver
is given log(target area / current area) per region, which equals the divergence of a scaling field (the solver's
divergence equals its input: measured ratio 1.00), and both fields take the same fraction of it in each iteration.

**Result.** All four synthetic tests and the US converge without overlap. On the combs, widths 6 and 12 give nearly the
shapes of the morph field alone.

![Morph field alone and with the scaling fields, in one unit](matched.png)

Alaska has to shrink to about 1.5% of its input area. It is thinned (shape score 0.03 morph alone, 0.29 with scaling,
0.88 in the combined loop of test 8): with equal strength, the morph does about half of its shrinking.

![Alaska: input outline over the three results](alaska.png)

World map (flat, by population), up to 2000 iterations:

| Variant | Converged | Iterations | Max error | Mean error |
|---|---|---|---|---|
| morph field alone (this study's step rule) | no, still improving | 2000 | 7,700% | 8.1% |
| with averaged scaling, width x1 | yes | 1510 | 10.0% | 0.47% |
| with averaged scaling, width x6 | no, still improving | 2000 | 198% | 1.9% |

The morph alone is held back by the French Southern and Antarctic Lands (population 140), 78 times their target area at
the end. The converged run has no overlapping pairs and 3 invalid polygons; Russia and Canada keep little of their shape
(score 0.14 and 0.13).

![World: area error per iteration](history_world.png)

![World: input and the converged result](matched_world.png)

For comparison, the library's morph on the same case does not converge with any of these options:

| Library options | Status | Iterations | Max error |
|---|---|---|---|
| default | completed | 500 | 5,800% |
| n_iter=2000 | stalled | 690 | 4,100% |
| grid=512, n_iter=2000 | stalled | 1560 | 830% |
| dt=0.1, n_iter=2000 | stalled | 1460 | 1,700% |
| prescale_components | stalled | 150 | 4,900% |
| high-quality preset | completed | 1000 | 1,800% |

`prescale_components` with the other options (grid 512, dt 0.1, 2000 iterations, high-quality preset) also stalls, after
150 to 390 iterations with a max error of 4,200% to 5,800%. Its pre-scaled groups overlap (64.6% of the area, test 1),
which the morph does not resolve.

**Conclusion.** Confirmed on the combs, and width x1 converges on the world map, where the library's morph does not.
Isolated land is still thinned.

## Test 13: the drop-off width as a distance

**Hypothesis.** One width in km serves maps of different size.

**Test.** Test 12's loop (both fields in one unit, averaged scaling), widths of 25 to 400 km on the US and the world, up
to 2000 iterations.

**Result.** On the US the width has no effect: 154 iterations and an Alaska shape score of 0.28 to 0.29 at every width.

| World, width | Converged | Iterations | Max error | Overlapping area | Invalid polygons |
|---|---|---|---|---|---|
| 25 km | yes | 1733 | 10.0% | 2% | 18 |
| 50 km | yes | 1461 | 10.0% | 0.7% | 16 |
| 100 km | yes | 1482 | 10.0% | 0.02% | 11 |
| 200 km | yes | 1510 | 10.0% | none | 3 |
| 400 km | no | 2000 | 17.7% | none | 1 |

The shape scores of Antarctica (0.24), Russia (0.13 to 0.14) and Canada (0.12 to 0.14) do not depend on the width.

**Conclusion.** About 200 km works for both maps. A narrower width lets groups overlap, a wider one slows convergence.
The width does not change how strongly isolated or large regions are distorted. The combs, which have no length unit,
need a width of several gaps.

## Test 14: split each group's size change by how much its neighbors interact with it

**Hypothesis.** A group with no neighbors that interact should only scale (keeps its shape); one whose neighbors' fields
disagree with its own should be left to the morph.

**Test.** Built on test 12's loop (one unit, whole-map morph, averaged Gaussian scaling). Each group has a share beta in
[0, 1]: it scales by (1 - beta) of its size change and the morph delivers beta of it, besides all changes within the
group. beta is a running average of r / tau, clipped to 1. r is either the relative difference between the blended field
and the group's own, taken over all its vertices, interior borders included ("fields differ"), or the mean weight
of other groups at those vertices ("nearness"). beta = 0
everywhere is option B with matched units; beta = 1 is the plain morph.

**Result.** All four synthetic tests and the US converge with every variant (53 to 80 iterations; 160 on the US). US: no
group interacts, beta is 0, Alaska's shape score is 0.84 (0.29 in test 12). Combs: with tau 0.25 the result is that of
the plain morph and the far islands stay squares; with beta = 0 the teeth are crushed, with tau 1 partly.

![Synthetic cases](shares_synthetic.png)

World map (200 km), 2000 iterations, no variant converged:

| Variant | Max error | Regions over 10% | Mean beta | Invalid | Antarctica | Greenland |
|---|---|---|---|---|---|---|
| scaling only (B) | 29% | 3 | 0 | 17 | 0.75 | 0.26 |
| fields differ, 0.25 | 35% | 6 | 0.74 | 1 | 0.88 | 0.10 |
| fields differ, 0.5 | 17% | 4 | 0.70 | 2 | 0.85 | 0.33 |
| fields differ, 1 | 17% | 4 | 0.57 | 7 | 0.83 | 0.36 |
| nearness, 0.25 | 56% | 5 | 0.63 | 6 | 0.84 | 0.15 |
| nearness, 1 | 97% | 5 | 0.37 | 10 | 0.76 | 0.29 |

The regions left are mostly very small ones inside the large group (Montenegro, Kosovo, Equatorial Guinea). Antarctica
keeps its shape (0.24 in test 12). Greenland is contested across a narrow strait and is thinned.

![World after 2000 iterations](shares_world.png)

**Conclusion.** Confirmed on the small cases and for isolated land. On the world map it gets close but does not converge,
and land next to a narrow strait is still thinned.

## Test 15: the share from a spatial field of the groups' required size change

**Hypothesis.** A fixed spatial field, weighted by distance, of how different the neighbors' required changes are is a
simpler and cheaper way to set test 14's share.

**Test.** `rho` is each group's log(target area / input area). Three Gaussian filters of land coverage, coverage x rho
and coverage x rho^2 give the weighted mean squared difference to the surrounding land (water excluded); the share is
its root over a threshold tau, clipped to 1. Because `rho` is per group, differences within a group do not count.
Computed once on the input, or again every 10 iterations on the current shapes. Normalized by the land within reach, or
by the whole neighborhood (water included).

**Result.** 5 to 15 ms per evaluation. All synthetic cases and the US converge. The equal squares and far islands get
share 0. Combs: the teeth survive at every width and match the plain morph from sigma 1 up. US: at sigma 200 km nothing
is shared (Alaska 0.82 to 0.84); at 600 km the filter reaches Alaska and it is thinned (0.15 to 0.25).

![Combs with the field, computed once](gfield_combs.png)

Recomputing matters where contacts form during the run (island in a bay, sigma 0.5: share at the end 0.01 once, 0.32
recomputed) and costs under 0.5 s in total on the US.

World map, 2000 iterations: no variant converged (sigma 200 and 400 km, tau 0.25 to 2).

- Normalized by land, computed once: max error about 450% in all four, from the Falkland Islands (5.5 x their target).
  They have little land of their own, so Argentina, 288 km away, gives them share 1, and they are smaller than a grid
  cell (275 km), so the morph cannot shrink them.
- Whole neighborhood, recomputed: max error 64% to 12,600%. Where the required changes differ by many log units, a faint
  contact still passes the threshold.

**Conclusion.** Confirmed on the small cases. Not on the world map: a threshold on the raw difference lets the extreme
values (very small populations) count as contested from far away.

## Test 16: capped difference and a finer grid

**Hypothesis.** Test 15 fails on the world map because of the extreme values and because small islands are below the
cell size.

**Test.** The field uses c x tanh(rho / c) instead of rho (c = 1 or 2, or no cap), in the neighborhood form at sigma
200 km, tau 0.5 and 2, recomputed. Grids of 256 cells (275 km on the world map) and 1024 cells (69 km). As baselines
without a field, on the same grids: the morph alone, scaling with the morph within groups (share 0), and test 12's
full morph plus full scaling. 2000 iterations at most.

**Result.**

| World map | 256 cells | 512 cells | 1024 cells |
| --- | --- | --- | --- |
| Morph alone | no (7,700%) | no (3,400%) | no (2,000%) |
| Full morph + full scaling | 1510 it | 242 it | 127 it, 18 s |
| Scaling + morph within groups | no (29%) | 538 it | 261 it |
| Field, six variants of cap and tau | none (35% or more) | not run | all six, 235 to 1307 it |

The number is the iteration at which the largest area error falls to 10%; in parentheses the best largest error of a
run that did not converge.

| 1024 cells | Overlap | Invalid regions |
| --- | --- | --- |
| Full morph + full scaling | 0.000002% | 1 |
| Scaling + morph within groups | 0.05% | 17 |
| Field | 0.3 to 1.5% | 6 to 16 |

![World map on the 1024-cell grid](grid_world.png)

The cap is not needed for convergence: the uncapped field also converges at 1024 cells. It lowers the damage to
Greenland (shape 0.33 to 0.56 at tau 2) and, on the US at sigma 600 km, to Alaska (0.17 to 0.61). The synthetic cases
converge as before with and without it. The time per iteration is about the same at 256 and 1024 cells.

**Conclusion.** The grid, not the cap or the field, decides whether the world map converges. On the fine grid the
field gives more overlap than either of the two loops without one. Canada and Russia are thinned in every variant:
they belong to the large group, so group scaling does not act on their shrinking relative to their neighbors.

## Test 17: scaling strength and pushing groups apart

**Hypothesis.** The scaling fields close the sea gaps (Japan and Taiwan end up against Asia); less scaling, or a push
where two groups' scalings approach each other, keeps them open.

**Test.** World map, 1024 cells. A (full morph plus full scaling) with the scaling fields at 0.1 to 1 times their
strength; B (scaling with the morph within groups) with 0.25 to 1 of each group's size change delivered by scaling and
the rest by the morph. Both with the push apart of test 4: where the scalings of two groups within about 480 km would
close the gap between them below about 240 km, both groups are translated apart, the smaller one more. Sea gaps are
measured between the 21 pairs of groups that are neighbors across water (less than 500 km in the input).

**Result.** The morph alone does keep the gaps, so the scaling closes them: the large group's factor of 1.06 about its
distant centroid moves Japan's side of Asia by about 700 km.

| 1024 cells | Iterations | Gap to Japan (input 62) | Gap to Taiwan (input 191) | Invalid | Japan | Antarctica | Greenland |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A at 0.25 | 223 | 53 km | 90 km | 1 | 0.59 | 0.03 | 0.07 |
| A at 1 | 127 | 27 km | 42 km | 1 | 0.46 | 0.12 | 0.31 |
| A at 1, push | 126 | 71 km | 83 km | 1 | 0.60 | 0.12 | 0.22 |
| B at 0.5 | 149 | 27 km | 35 km | 0 | 0.47 | 0.13 | 0.31 |
| B at 1 | 261 | 0 km | 0 km | 17 | 0.13 | 0.81 | 0.50 |
| B at 1, push | 135 | 74 km | 241 km | 1 | 0.53 | 0.83 | 0.73 |

The last three columns are shape scores (1 is unchanged). All of these runs converge. Less strength keeps the gaps
better and protects isolated land less.

![World map with and without the push apart](push_world.png)

On the synthetic cases and the US the push changes little: B still crushes the combs, and Alaska's score is unchanged
(0.29 in A, 0.85 in B).

![Synthetic cases with and without the push apart](push_small.png)

**Conclusion.** Confirmed on the world map. B with the push is the best world result so far: converged, almost no
overlap, gaps open and isolated land kept. The push counters only the scaling, not the morph, and does not help where
groups interlock. Canada and Russia are unchanged.

## Test 18: least-squares translations instead of blending

**Hypothesis.** A weighted average of two scaling fields pushes too little and deforms the facing coasts. Giving each
group a rigid translation, chosen for all groups together so that the sea between them does not close, separates them
without deforming them.

**Test.** Each group moves by `v(x) = s (x - c) + t`, plus the morph. No blending. For pairs of points on facing
outlines, the change of the gap (including the morph's) is penalized only where the gap closes; a point inside the other
group is pushed out. The translations are the weighted least-squares solution, with a small cost per unit area for
translating. "Full": the morph delivers every region's whole change. "Within": the morph delivers only what scaling does
not. "Free scaling": `s` is also solved for, between none and the target, and the morph takes the rest.

**Result.** On two squares of width 2, 0.5 apart, both growing 1.5 times, the solve gives the hand-calculated
translations (0.5 to hold the gap, 0.625 to grow it with the squares).

![Two close squares and the combs, blended fields against least squares](ls_small.png)

- Close squares (0.01 apart): no overlap, the gap stays 0.01.
- Combs, full and within: the two combs are pulled out of each other. No overlap; in "within" each comb keeps its exact
  shape.
- Combs, free scaling: they stay interlocked, the scaling is handed to the morph, and the result looks like a plain
  morph. They touch, with 0.03% overlap at gap 0.02.

Three details were needed: penalize only closing (penalizing every change averaged in side points and pushed too
little), measure the gap to the outline and not to its sample points, and bound `s` inside the solve.

**Conclusion.** Confirmed on the squares and combs. Not yet run on closed interlocks (island in a bay, nested rings),
where nothing can be pulled out, on the US or on the world map.

## Test 19: an uneven source inside each region

**Hypothesis.** The combs could stay interlocked if growth went to the base, which has room, and not to the teeth.

**Test.** Morph alone on the squares and combs. Each region's source is uneven: a growing region grows mainly away from
other groups, a shrinking one shrinks mainly near them; the region's total is unchanged.

**Result.** The base takes more of the growth, but the channels still close: the gap left is 0.015 to 0.046 for an input
of 0.1 (0.052 with a uniform source), and 0.002 to 0.005 for 0.02 (0.008). The teeth of the shrinking comb become
threads.

![Combs and squares with an uneven source](room.png)

**Conclusion.** Refuted. The morph's velocity is a potential flow, set entirely by where area is gained and lost; a tooth
without any area change is still deformed by the flow around it. Keeping shapes and channels needs a solve that
penalizes deformation, not another source.

## Test 20: least-squares translations on the world map, and the input gap as a floor

**Test.** Test 18 on the world map. Optionally a gap may close only down to the input gap (up to about 240 km) and one
below it has to open again.

**Result.** About 0.3 s per iteration.

| World, 1024 cells | Iterations | Touching neighbors | Gap to Japan (input 62) | Gap to Taiwan (input 191) | Invalid | Antarctica | Greenland |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B with push (test 17) | 135 | 1 of 21 | 74 km | 241 km | 1 | 0.83 | 0.73 |
| Within, no floor | 141 | 0 of 21 | 2733 km | 1358 km | 0 | 0.83 | 0.84 |
| Within, floor | 146 | 0 of 21 | 243 km | 246 km | 0 | 0.83 | 0.84 |
| Full, floor | 127 | 0 of 21 | 272 km | 243 km | 0 | 0.12 | 0.27 |
| Within, scaling solved for, floor | 138 | 0 of 21 | 238 km | 243 km | 0 | 0.83 | 0.84 |

All have almost no overlap. With the scaling solved for and no floor the run did not converge in 2000 iterations.

![World: push apart against least-squares translations](ls_world.png)

**Conclusion.** Confirmed. Least squares within groups with the floor is the best world result so far. Without the floor,
separating costs almost nothing and islands drift far away. Gaps can still end wider than the input: the floor only
limits closing, and the cost of translating applies per step, not to the total movement.

## Test 21: blended scaling on the combs at several widths

**Hypothesis.** Where the scaling fields of two interlocking groups cancel (at the teeth), the size change happens where
they do not (at the base), if the blend is wide enough to cover the interlock.

**Test.** Both combs, blend widths 0.5 to 8 times the world's relative width, with scaling only (B; each comb is one
region, so there is no morph) and with morph plus scaling (A).

**Result.** With scaling only and width 2 to 8 (gap 0.02) or 4 to 8 (gap 0.1), the teeth stay nearly straight and
interlocked and the growth goes to the base. The gap left is 0.012 to 0.013 of 0.02 and 0.053 to 0.061 of 0.1, without
overlap. At width 1 and below the teeth are crushed or bent. With the morph added, the teeth are bent more, since the
morph acts on them.

![Combs at several blend widths](cancel.png)

**Conclusion.** Confirmed. This corrects tests 17 and 19: B does not crush the combs when the blend is wide enough, and
the current fields can put the change at the base. Not yet run at these widths on the US or the world map.

## Test 22: one velocity field from a stiffness-weighted fit of the strain

**Hypothesis.** A single field on the grid whose land is stiff and wants uniform growth, and whose water is soft, moves
groups apart without a separate push, since only the gradients of the scaling are prescribed.

**Test.** Each iteration solves for `v` minimizing `sum k |strain(v) - wanted|^2` on a staggered grid (sparse direct
solve). Variants: the same stiffness everywhere; water 100 or 10,000 times softer than land; stiff narrow channels;
boxed-in land asking for no change; and a penalty on rotation. 256 cells.

**Result.**

- The same stiffness everywhere is the morph (squares' shape 0.82), which the morph's FFT solves in milliseconds.
- Squares, soft water: each stays square (1.0) and they move apart by themselves.
- Combs, soft water: the pair curls, one growing and one shrinking, since bending costs little strain. The rotation
  penalty stops it, and the result then looks like the morph: the teeth of one comb widen, the other's become thin.
- A solve takes about 1 s at 256 cells; with the rotation penalty at full weight the two velocity components decouple and
  it takes 0.4 to 0.55 s. An earlier run at 512 cells took 6 to 12 s per solve. Not measured at 1024.

![Stiffness-weighted solve on squares and combs](elastic_rot.png)

**Conclusion.** Confirmed for separate groups. Refuted for interlocking ones: every part of a region asks for the same
growth and the misfit is shared by teeth and base. Blended scaling with a wide blend (test 21) does better on the combs.

## Test 23: the stiff solve wanting the strain of the blended fields

**Test.** Test 22's solve, where land wants the strain of the blended scaling fields (widths x1, x4, x8) instead of its
region's uniform growth.

**Result.** It reproduces the blend alone: the combs keep their teeth at x4 and x8, and the close squares are stretched
(shape 0.78).

![Blend alone against the stiff solve with the blend's strain](elastic_blend.png)

**Conclusion.** Refuted. Where the blend cancels, the demand that would have moved the squares apart is gone as well.

## Test 24: the push apart with a wide blend

**Test.** Test 17's loop (blended scaling, morph within groups, push apart) on the squares and combs at widths x1, x4
and x8, with and without the push.

**Result.**

| | x1 | x1, push | x4 | x4, push |
| --- | --- | --- | --- | --- |
| Close squares, shape | 0.78 | 1.0 | 0.78 | 1.0 |
| Combs | crushed | crushed | teeth kept | teeth kept |
| Gap on combs (input 0.1 / 0.02) | 0.009 / 0.000 | 0.003 / 0.000 | 0.053 / 0.012 | 0.050 / 0.012 |

No overlap at x4 and x8. The shape scores of the combs stay low (0.2 to 0.4) because one comb triples in area and its
base takes the change.

![Squares and combs with and without the push apart](push_width.png)

**Conclusion.** Confirmed. The push removes the closing that rigid movement can resolve, and the wide blend handles the
rest. It needs no grid solve. Not yet run at these widths on the US or the world map.

## Test 25: stiffer land next to another group

**Test.** Test 22's solve (soft water, rotation penalty), with land next to another group 10 or 100 times stiffer than
other land, with uniform growth, or with that land asking for no change and the rest of the region taking its share.

**Result.** Stiffness alone changes almost nothing: the stiff land follows the same uniform growth. Asking for no change
there moves the growth of the combs to the base, teeth interlocked, with a gap of 0.063 of 0.1 at best. The close
squares are then pinched at their facing edges (shape 0.83 to 0.88), though they could have moved apart.

![Squares and combs with stiffer land next to another group](elastic_land.png)

**Conclusion.** Partly confirmed for the combs, refuted for the squares. Being close to another group does not tell
whether that land is boxed in. Test 24 does better on both.

## Test 26: the blended scaling and push as a field on the grid

**Test.** The weighted average of the groups' scalings, including the push, is evaluated at the grid cells and
interpolated at the points, instead of being computed at each point. Squares and combs at widths x1 and x4, US and world
at x1.

**Result.** The same results: the world map converges in 135 iterations either way with the same shapes and gaps, and
the squares and combs at x4 agree. At x1 on the combs, whose gaps are narrower than a cell, one or two regions become
invalid. The prototype's grid version is slower (240 s against 35 s on the world map), almost all of it in unoptimized
distance queries.

**Conclusion.** Confirmed. The candidate can be one field added to the morph's, which also moves water and other layers.

## Test 27: a coast scaling field for Canada and Russia

**Hypothesis.** A region's own scaling, strong on its coast and fading to nothing at its land borders, keeps the shape of
the parts far from neighbors.

**Test.** Test 17's B with push on the world map, plus a scaling field for Canada and for Russia, at full strength 500 or
1500 km from the land borders, about the country's center or each polygon about its own.

**Result.** Shape scores of the mainland (largest polygon):

| Variant | Canada | Russia | US | Greenland (whole) | Invalid |
| --- | --- | --- | --- | --- | --- |
| No region field | 0.10 | 0.14 | 0.74 | 0.73 | 1 |
| 500 km, each island about its own center | 0.38 | 0.25 | 0.76 | 0.26 | 9 |
| 1500 km, each island about its own center | 0.34 | 0.20 | 0.75 | 0.20 | 5 |
| 1500 km, about the country center | 0.13 | 0.20 | 0.72 | 0.37 | 6 |

About the country center the far islands are dragged inward and tangle. The 500 km run of that kind did not finish in
10 minutes.

![Canada and Russia without and with their own coast field](region.png)

**Conclusion.** Confirmed with each island about its own center: Canada keeps a recognizable mainland instead of a
thread. Greenland is damaged, presumably because Canada's field reaches it, and more regions are invalid.

## Test 28: the coast field without separate island scaling

**Test.** Test 27's fields, not applied to other landmasses, with two other treatments of the region's islands: the field
acts on the mainland only and the islands are left to the morph, or each island is shifted with the nearest mainland
coast, without scaling of its own.

**Result.**

| Variant | Canada mainland | Russia mainland | Greenland | Invalid | Gap to Japan (input 62) |
| --- | --- | --- | --- | --- | --- |
| No region field | 0.10 | 0.14 | 0.73 | 1 | 74 km |
| Mainland only, 500 km | 0.21 | 0.25 | 0.72 | 8 | 88 km |
| Mainland only, 1500 km | 0.21 | 0.19 | 0.72 | 4 | 81 km |
| Islands follow the coast, 500 km | 0.45 | 0.25 | 0.79 | 8 | 452 km |
| Islands follow the coast, 1500 km | 0.26 | 0.19 | 0.77 | 5 | 497 km |

All converge. A long thin arc of Canada's northern islands is there in every variant, also without a region field.

![Canada and Russia with the island treatments](region_islands.png)

**Conclusion.** Islands that follow the coast, at 500 km, give the best Canada and stay together, and keeping the field
off other landmasses keeps Greenland. It leaves more invalid regions and moves Japan much farther out.

## Test 29: each region's own factor about its group's center

**Hypothesis.** Scaling every region by its own factor, all about the group's center, controls each region's area
without moving neighbors with the same factor apart.

**Test.** Test 24's loop with push, with each region's growth factor in place of its group's; a border point takes the
mean of the regions that share it. US and world, with the morph and with scaling alone.

**Result.** It fails. US: converges by area (132 and 190 iterations) with 10 to 13% overlap and 44 to 45 invalid
regions. World, scaling only: not converged after 2000 iterations, 80% overlap, 161 invalid regions. The world run with
the morph did not finish within 25 minutes.

![Region factors about the group center](rates.png)

**Conclusion.** Refuted. With a factor that varies from region to region, the field `(e(x) - 1)(x - c)` has divergence
`2(e - 1) + (x - c) . grad e`. The second term grows with the distance from the center, so borders are thrown far out
and outlines cross. A field with a prescribed divergence and no such term is what the morph solves for.

## Test 30: blend width x4 on the US and world maps

**Test.** Test 17's B with push at width x4, the width the combs need, on the US and world maps, 2000 iterations.

**Result.**

| | x1 | x4 |
| --- | --- | --- |
| US | converges in 74, Alaska 0.85 | the same |
| World | converges in 135, 1 invalid | not converged, max error 423%, 6 invalid |
| World, neighbors across water touching | 1 of 21 | 2 of 21 |
| World, Japan / Canada shape | 0.53 / 0.09 | 0.15 / 0.01 |

![US and world at blend width x1 and x4](x4.png)

**Conclusion.** Refuted: one width does not serve both. The width stays at x1, and interlocking shapes such as the combs
are a known limit of this candidate.

## Test 31: inside the library's morph loop

**Hypothesis.** The scaling and push, put on the grid and added to the solver's field before the library normalizes it,
work with the library's own step size, recompute schedule and stall detection.

**Test.** `morph_geometries` with its defaults, 1024 cells and up to 2000 iterations, the input segmentized as in the
earlier tests. The density and the solver are replaced from outside; the library's code is unchanged. Three solver
inputs: unchanged (target over area, minus 1), and with each group's share removed, as a ratio or as a logarithm. US and
world maps.

**Result.** All three converge on both maps.

| | US: iterations / Alaska | World: iterations | Antarctica | Greenland | Japan | Invalid |
| --- | --- | --- | --- | --- | --- | --- |
| Library as it is | 232 / 0.03 | not converged, max error 377% | 0.00 | 0.00 | 0.53 | 3 |
| Input unchanged | 393 / 0.32 | 606 | 0.17 | 0.25 | 0.57 | 1 |
| Share removed, ratio | 519 / 0.89 | 655 | 0.95 | 0.65 | 0.45 | 1 |
| Share removed, log | 550 / 0.85 | 849 | 0.84 | 0.67 | 0.51 | 1 |

Shape scores, 1 is unchanged. Each of the three scaling runs has one touching pair of neighbors across water, out of 21,
and no overlap to speak of. On the world map the scaling field takes 72 to 96 of the 77 to 102 seconds; it is not
optimized.

![The library's loop with the three solver inputs](gstep.png)

**Conclusion.** Confirmed. The mode needs no step rule of its own. Removing the share is what keeps isolated land, and the
ratio form is enough: it is the library's own density, taken relative to the group's.

## Test 32: Taiwan's surroundings, and a faster scaling field

**Test.** (a) Test 31's results around Taiwan: its shape and the distance to its neighbors. (b) Where the time of the
scaling field goes, and the same field computed with less work: the drop-off cut at five widths, one pair of
rasterizations for all groups' land instead of one per group, and two filters that skip points out of reach.

**Result.** (a) The ratio form draws Taiwan thin against China and puts Japan far away. The other two keep it in open
water.

| | Input | Input unchanged | Share removed, ratio | Share removed, log |
| --- | --- | --- | --- | --- |
| Gap to China | 191 km | 76 km | 107 km | 266 km |
| Gap to Japan | 817 km | 492 km | 1737 km | 493 km |
| Width over length | 0.31 | 0.35 | 0.17 | 0.35 |

![East Asia in the input and test 31's results](taiwan.png)

(b) The faster field differs from the earlier one by at most 1 part in 10,000, and every result of test 31 is unchanged.
A grid distance transform instead of the nearest-point search was off by 35% and was dropped. Runs one at a time:

| World map | Run | Of which scaling field |
| --- | --- | --- |
| Library as it is (2000 iterations, not converged) | 8.5 s | |
| Input unchanged | 9.4 s | 6.0 s |
| Share removed, log | 12.9 s | 8.4 s |

Over the first 30 iterations the field took 3.1 s before and 0.4 s with the first two changes. On the US the runs take
6 to 8 s.

**Conclusion.** The log form replaces the ratio form of test 31: it keeps isolated land about as well and places Taiwan
better. It takes more iterations (849 against 655). A region that must grow fourfold asks for +3 in the ratio form and
one that must shrink fourfold for -0.75; the logarithm treats both alike, which is the likely reason. Not tried: reusing
the library's rasterization, a coarser grid for the scaling field.

## Test 33: on the sphere

**Test.** The library's sphere morph on the main branch, unchanged, with the density and the solver replaced from
outside as in test 31. Each group scales about its center along great circles (velocity `2 r tan(t/2)`, `t` the angle
from the center), which grows all its area at the rate `2 r`; the push is a rotation; distances are great-circle
distances. World map, 1024 cells around the equator.

**A finding about the groups.** Europe and the Americas are one group only because French Guiana is part of France. This
holds for every world run of this study, flat or spherical, and for `prescale_components` of the library. The runs
were therefore also made with groups of polygons. A polygon smaller than the blend width squared stays with the largest
polygon of its region: with every small island a group of its own, islands shrank to zero area and the run stopped.

**Result.**

| Variant | Converged | Iterations | Antarctica | Greenland | Australia | Japan | Run |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Library sphere morph as it is | yes | 994 | 0.00 | 0.00 | 0.30 | 0.44 | 7 s |
| Grouped by country, input unchanged | yes | 595 | 0.11 | 0.23 | 0.58 | 0.58 | 47 s |
| Grouped by country, log | no | 2000 | 0.98 | 0.38 | 0.90 | 0.60 | 149 s |
| Grouped by polygon, input unchanged | yes | 627 | 0.04 | 0.17 | 0.60 | 0.58 | 78 s |
| Grouped by polygon, log | yes | 895 | 0.34 | 0.55 | 0.91 | 0.48 | 112 s |

Shape scores, 1 is unchanged, each region judged in an equal-area projection centered on it. Grouping by polygon lowers
the largest angle of the large group from its center from 130 to 77 degrees.

![World on the sphere](sphere.png)

**Conclusion.** The design carries over to the sphere. The log form converges there only with groups of polygons, and
then keeps South America, Australia and Greenland better than the library; Canada and Russia stay thin, and Japan moves
east across longitude 180. The scaling field is not optimized for the sphere and takes most of the run time.

## Test 34: the pointed tip of southern Africa on the sphere

**Hypothesis.** Test 33's scaling field grows areas evenly but stretches a shape unevenly far from the center: at the
angle `t` it stretches away from the center `1 / cos t` times as much as across it. South Africa lies 62 to 77 degrees
from the center of its group, a factor of up to 4.6.

**Test.** The same run (groups of polygons, log) with the velocity `R r sin(t)`, which stretches equally in all directions
but grows areas less far from the center; it is scaled so that the group's total area grows at about the same rate.

**Result.** Confirmed: the point is gone.

![Southern Africa](africa.png)

| Shape score | South Africa | Argentina | India | Greenland | Japan | Canada |
| --- | --- | --- | --- | --- | --- | --- |
| Library as it is | 0.66 | 0.48 | 0.63 | 0.00 | 0.44 | 0.12 |
| Even area growth (test 33) | 0.58 | 0.73 | 0.68 | 0.55 | 0.48 | 0.21 |
| Even stretching | 0.73 | 0.64 | 0.68 | 0.36 | 0.57 | 0.24 |

It converges in 856 iterations with no invalid polygon; 2 of 20 pairs of neighbors across water touch (1 before).

![The world with both fields](sphere_keep.png)

**Conclusion.** The field with even stretching is the better default on the sphere. The uneven total growth it causes is
corrected by the loop. Greenland keeps less of its shape with it; the reason is not traced.

## Test 35: why Madagascar moves north against Africa

**Test.** Test 34's run (groups of polygons, log, even stretching), adding up at every step how far each cause carries
Madagascar, Mozambique and South Africa.

**Result.** In km east and north.

| | Own scaling | Push | Morph | Total | Library as it is |
| --- | --- | --- | --- | --- | --- |
| South Africa | -1342, -2517 | -109, -166 | -253, 1175 | -1704, -1508 | -799, -347 |
| Mozambique | -1008, -2478 | -131, -147 | -786, 858 | -1925, -1767 | -1017, -769 |
| Madagascar | -2, -7 | 13, -7 | -1024, 579 | -1013, 565 | -864, -909 |

The scaling fields of other groups do not reach Madagascar.

**Conclusion.** Confirmed: it is the center. Afro-Eurasia grows about a center at latitude 38, which carries southern
Africa about 2,500 km south. Madagascar is a group of its own, scales about its own center and is not carried along; the
morph alone moves it. A uniform scaling about another center has the same shapes and only another position, so this is a
matter of where landmasses end up relative to each other.

## Test 36: nearby landmasses ride along

**Hypothesis.** A smaller group that is also carried, rigidly, by what a larger group does at its facing coast ends up
where it belongs relative to it.

**Test.** Test 34's run with that motion added, on the sphere. It is a rotation: the average over the group's own coast
of the larger group's velocity at the nearest point, weighted by `exp(-(distance / reach)^2)`. The weight is the mean
over the whole coast, so that one near point, as at the Bering Strait, does not drag a large group. Reaches of 1000 and
2000 km.

**Result.** Confirmed. Madagascar against Mozambique, its movement differs from Mozambique's by:

| | East | North |
| --- | --- | --- |
| Library as it is | 153 km | -140 km |
| Without riding along | 1055 km | 2341 km |
| Reach 1000 km | 860 km | 1415 km |
| Reach 2000 km | 557 km | 332 km |

Shapes are kept: South Africa 0.73, Argentina 0.64, Canada 0.25 as before; Greenland improves from 0.36 to 0.48,
Madagascar goes from 0.86 to 0.84. One polygon is invalid (none before); the run time is the same.

![The sphere world with nearby landmasses riding along](follow.png)

**Conclusion.** Riding along with a reach of 2000 km is adopted for the sphere. It moves landmasses relative to each
other and does not reduce how far a large group's far parts travel. The reach is a new setting, tried on this map only.

## Test 37: groups of polygons and riding along on the flat world map

**Test.** Test 32's flat world run (log), with groups of polygons as in test 33, without and with riding along (reach
2000 km).

**Result.** All converge, each with 1 invalid polygon.

| Shape score | Canada | Greenland | Argentina | Australia | South Africa | Antarctica |
| --- | --- | --- | --- | --- | --- | --- |
| Library as it is (not converged) | 0.11 | 0.00 | 0.52 | 0.32 | 0.67 | 0.00 |
| Grouped by country | 0.09 | 0.67 | 0.40 | 0.88 | 0.72 | 0.84 |
| Grouped by polygon | 0.22 | 0.57 | 0.75 | 0.94 | 0.69 | 0.34 |
| Grouped by polygon, riding along | 0.23 | 0.70 | 0.75 | 0.95 | 0.69 | 0.28 |

Madagascar's movement differs from Mozambique's by 973 km east and 1959 km north without riding along, and by 385 and
302 km with it (library: 69 and -89 km). The runs take 13 s grouped by country, 18 s by polygon and 22 s with riding
along.

![The flat world map by grouping, and southern Africa](flat_follow.png)

**Conclusion.** Both carry over to the flat map. South America is no longer stretched, and Canada, Argentina and
Australia improve. Southern Africa is drawn narrower than in the library's result although its score is about the same;
the cause is not traced. Antarctica loses shape when its polygons form separate groups.

## Test 38: scaling strength 0.5, North America and the US

**Test.** The strength is the share of each group's size change that the scaling does; the morph does the rest (test
17's control, now with the log input, groups of polygons and riding along, reach 10.6 blend widths). World map flat and on
the sphere at 1 and 0.5; North America alone and the US at 0 (the library), 0.5 and 1.

**Result.** All runs converge.

| | Library | Strength 0.5 | Strength 1 |
| --- | --- | --- | --- |
| Americas on the flat world map, north-south / east-west extent | 0.84 / 0.69 | 0.73 / 0.72 | 0.61 / 0.60 |
| World: Australia / Greenland / Argentina | 0.32 / 0.00 / 0.52 | 0.61 / 0.32 / 0.63 | 0.95 / 0.69 / 0.75 |
| North America: Greenland / Cuba | 0.00 / 0.39 | 0.22 / 0.56 | 0.81 / 0.83 |
| North America: Canada / USA / Mexico | 0.26 / 0.74 / 0.58 | 0.24 / 0.75 / 0.59 | 0.23 / 0.76 / 0.60 |
| US: Alaska / Hawaii | 0.00 / 0.86 | 0.36 / 0.92 | 0.78 / 0.97 |
| US: Texas / California / Michigan | 0.69 / 0.55 / 0.77 | 0.69 / 0.54 / 0.77 | 0.69 / 0.53 / 0.76 |

Shape scores, 1 is unchanged. Extents are relative to the input.

![World flat and on the sphere](half_world.png)

![North America and the US](half_regions.png)

**Conclusion.** Strength 0.5 trades shape for extent roughly half way. Within one landmass the strength changes next to
nothing: Canada in North America and the contiguous states of the US come out the same at every strength and as in the
library's result. The scaling only acts on a landmass's total size, so thinning inside a landmass is the morph's.

## Test 39: components from polygons with island linking

**Hypothesis.** The planned rule splits only along real landmass boundaries, for a wide range of cut-offs.

**Test.** `gcomp.components`: polygons that share a border are one landmass; a region's other polygons join its nearest
anchored polygon (one that shares a border with another region, or its largest) chain by chain while the gap is below the
cut-off; a leftover smaller than the blend width squared stays with the largest polygon. Linking never merges two
landmasses. World, US states, US counties. `run_components.py`.

**Result.**

| Components | World | US states | US counties |
| --- | --- | --- | --- |
| Whole regions (today) | 25 | 4 | |
| Polygons, contact only | 54 | 5 | |
| Planned rule, cut-off 100 / 250 / 500 / 1000 km | 39 / 33 / 33 / 32 | 5 at all four | 38 at 47 km, 32 at 250 km |
| Cut-off 0.04 x sqrt(total land area) | 33 (486 km) | 5 (122 km) | 35 (122 km) |

![World and US components: today, contact only and the planned rule](components.png)

The five Hawaiian counties are five components: linking works within one region only.

**Conclusion.** Confirmed on the world and US maps. Without the restriction "never merges two landmasses", Indonesia would
link Asia (through Borneo) to Papua New Guinea (through New Guinea).

## Test 40: blend width from the region size, and grids of 256, 512 and 1024 cells

**Hypothesis.** A width of 0.44 x sqrt(median region area) works as well as the total-area width, and the design holds at
the library's default grid of 256 cells.

**Test.** `gcomp.py`, the planned design: the input is not densified, coasts are sampled at a sixth of the width, zero
values are floored at `error_floor`, riding along reaches 10.6 widths. `run_comp.py`.

**Result.** The width is 190 km on the world map (188 before) and 165 km on the US (47 before). On the US both widths give
the same shapes; at 256 cells the narrow one leaves 7 invalid regions, the wide one none. All US runs converge.

| World map | 256 cells | 512 cells | 1024 cells |
| --- | --- | --- | --- |
| Library | stalled, 4130%, 3 invalid | stalled, 831%, 23 invalid | not converged, 379%, 5 invalid |
| Flow | stalled, 406%, 11 invalid | converged (530), 5 invalid | converged (871), 1 invalid |

Percentages are the largest area error. A cell is about 280 km at 256, so the blend width is narrower than a cell.
At 384 cells flow converges (633 iterations).

**Conclusion.** The width rule holds on these two maps. The default grid does not work for the world map.

## Test 41: what fails on the coarse grid, and how much of the share to remove

**Hypothesis.** With the whole component share removed from the solver input, a size change that the blended field does
not deliver is never corrected.

**Test.** World map at 256 cells: other widths, no riding along, a bound on a component's log size change; then less of
the share removed (strength below 1, a fixed fraction, a dead band) and "delivered share": the mean divergence of the
blended field over each component's land is measured, and only that part of the share is removed.

**Result.** At 256 cells: width 300 km 19%, width 500 km 90%, no riding along 34%, bounded change 300 to 5360%, strength
0.5 to 0.9 11 to 22%, removing 0.5 to 0.9 of the share 14 to 20%, delivered share 23%. None converges. With the delivered
share 512 and 1024 cells converge (537 and 835 iterations, 3 and 1 invalid). The US is unchanged.

| World, shape score (full share / delivered share) | 512 cells | 1024 cells |
| --- | --- | --- |
| Antarctica | 0.82 / 0.88 | 0.82 / 0.87 |
| Greenland | 0.63 / 0.46 | 0.77 / 0.52 |
| Australia | 0.93 / 0.93 | 0.94 / 0.95 |
| Japan | 0.62 / 0.68 | 0.74 / 0.73 |

![World map at three grids: library, full share and delivered share](p1_world.png)

![US at three grids](p1_us.png)

At 256 cells flow draws long thin threads on the world map, with either share.

**Conclusion.** Confirmed: the open loop is the cause. The grid must still resolve the blend (about one cell per width or
finer). The delivered share costs part of Greenland's shape.

## Test 42: ladders of grids

**Test.** The flow mode on each level with the components of the input, stopping at the first converged level.
`run_ladder.py`.

**Result.** Ladders 256, 512 and 128, 256, 512 stall (22 to 5180%): a coarse level that fails leaves damage that the finer
levels do not repair. Ladders starting at 384 or 512 converge on their first level.

**Conclusion.** Refuted: "flow on every level" needs levels that resolve the blend.

## Test 43: synthetic cases with polygon components and riding along

**Test.** The earlier synthetic cases and an island string of one region off a mainland, at 256 and 1024 cells.
`run_synth.py`.

**Result.** All converge without overlap. On the interlocking combs the planned design is far worse than the library: the
region-size width (2.6 units against gaps of 0.1) draws a long spike from one comb, the total-area width tears it open.

![Synthetic cases with both widths](comp_synthetic_1024.png)

Switching off riding along and the push changes nothing: the cause is the blend with the full share removed. A comb is a
component of one region, so its solver input is zero and only the scaling can change its area.

![The same without riding along and without the push](comp_parts_1024.png)

With strength 0.5, or with the delivered share, the combs with the region-size width come out as in the library. With the
total-area width the delivered share does not mend them.

![Strength 1 and 0.5](comp_share_1024.png)

![Full share and delivered share](comp_delivered_1024.png)

**Conclusion.** The delivered share with the region-size width passes every synthetic case.

## Test 44: zero values and tiny regions

**Test.** One zero-value region, a component of zero values, a component at 1e-6 of its area, a tiny separate region.

**Result.** The log input of test 31 (zero source for a zero value) does not converge with one zero-value region at 1024
cells (185%). With the target floored at `error_floor` x the mean target, all four converge.

![Degenerate inputs](comp_degenerate_1024.png)

**Conclusion.** The floor is required.

## Test 45: the sphere at 256 and 512 cells

**Test.** The sphere prototype of tests 34 to 36 (full share, earlier grouping) at 256 and 512 cells around the equator.

**Result.** Flow converges at both (511 and 465 iterations; 8 and 0 invalid). The library converges at 256 (1044) and not
at 512 (20.7%). Japan's shape score is 0.26 at 256 and 0.53 at 512. The delivered share has not been run on the sphere.

![Sphere at 256 and 512 cells](p1_sphere.png)

**Conclusion.** The sphere is less sensitive to the grid; its cells at 256 are about 156 km.

## Test 46: US counties

**Test.** 3221 counties and county equivalents with Alaska, Hawaii and Puerto Rico, delivered share, up to 2000
iterations.

**Result.**

| 1024 cells | Status | Counties over 10% | Median error | Invalid | Time |
| --- | --- | --- | --- | --- | --- |
| Library | stalled (660) | 763 | 0.7% | 350 | 11 s |
| Flow, width 17.6 km (region size) | stalled (1430) | 1046 | 2.9% | 170 | 134 s |
| Flow, width 47 km (total area) | stalled (290) | 3029 | 148% | 0 | 28 s |

At 512 cells flow stalls after 310 iterations.

![Counties: input, library and flow](p1_counties.png)

**Conclusion.** Neither converges. Flow keeps Alaska from becoming threads but is not an improvement overall. The
region-size width is far better than the total-area one.

## Test 47: today's pre-scaling with the polygon rule, and its overlap

**Test.** Flat pre-scaling with components from whole regions and from polygons, then the library's morph at 512 cells.
`run_prescale.py`.

**Result.** World: overlap after pre-scaling 2.0% and 3.8%; both stall (4190% and 3080%); Argentina 0.48 and 0.79. US: no
overlap, the same results. The overlap check takes 0.05 s. The 64.6% quoted in test 12 is the overlap at the end of the
morph; after pre-scaling it is 2.0%.

![Pre-scaling with both rules](p1_prescale.png)

**Conclusion.** The polygon rule keeps South America and does not make `prescale` converge on the world map.

## Test 48: second pass, density modifiers, run time

**Result.**

- After a first pass, components computed from the output join no regions that were apart (33 before, 32 and 33 after).
- `DensitySmooth` rescales by a ratio of means. On the log input this is harmless unless the mean is near zero. Feeding
  the solver `target_density x (1 + source)` gives the same velocity field (the constant is removed by the solver) and lets
  modifiers and saved internals see values around the target density. Not run in a morph.
- The solver input is divided by `area_scale` before the solve; the scaling field must be in the same unit.

| Run time, one run at a time | Library | Flow (delivered share) |
| --- | --- | --- |
| US, 256 cells | 0.8 s | 4.1 s |
| World, 512 cells | 2.4 s (stalled) | 7.1 s |
| World, 1024 cells | 7.7 s (not converged) | 16.4 s |

## Where this stands

The evaluation of the plan for the library change, with the proposed pull requests and the open decisions, is in
[evaluation.md](evaluation.md); the plan it evaluates is [plan.md](plan.md).

**Starting point:** components from polygons with island linking (test 39); each component scales as one shape; the
fields are blended with a width of 0.44 x the typical region size (test 40); colliding components are pushed apart and
smaller ones ride along; only the delivered part of a component's size change is removed from the solver input (tests 41,
43); targets are floored (test 44).

**Known limits**

- The grid must resolve the blend width: the world map needs 384 cells or more, not the default 256 (tests 40, 42).
- US counties converge neither with this mode nor without (test 46).
- Canada and Russia are drawn thin. A coast field per country improves them, with more invalid regions (test 28).
- Islands that are separate regions (Hawaii by county) are scaled separately (test 39).

**Set aside:** the stiffness-weighted solve (tests 22, 23, 25), factors per region (test 29), the distance field for
the mix (tests 14 to 16) and least-squares translations (tests 18, 20), which give a clean world map but pull
interlocking shapes apart.

## Open points

- Turning down combined with the push has not been tried; it might let Greenland keep its own scaling.
- At the end of the world run only 2 of 25 groups have full scaling. Only six countries were inspected.
- The extra run time of test 9 has not been profiled.

## Limits

- Prototypes with few settings tried. The combined loop has a simpler step-size control than the library's morph.
- Flat maps only; landmarks and the sphere were not tested in tests 3 to 9.
- Times are single runs on one machine.

## Reproducing

`sh reproduce.sh` runs every script in the order of the tests (about 20 minutes). It needs the sibling directory
`flow-prescale-study` and a carto-flow checkout.

figure: world_blend.png — Test 3: rigid groups with check, and blended velocities at two distances.
figure: world_push.png — Test 4: blending with and without the push, with country shapes.
figure: final.png — Test 5: both versions optimized; world, country shapes and combs.
figure: combs.png — Test 6: interlocking combs; top, the earlier case (gaps 0.1 and 0.3); bottom, every gap 0.02.
figure: trace.png — Test 7: the combs under blending, step by step.
figure: fields_simple.png — Test 7: full and Gaussian-localized comb fields, and the plain average of each pair.
figure: fields_combs.png — Test 7: each comb's scaling field, raw and weighted, with their average and sum.
figure: fields_tooth.png — Test 7: the same fields around one tooth and its two gaps.
figure: fields_gauss.png — Test 10: comb fields with the power-law and the Gaussian drop-off.
figure: fields_gauss_tooth.png — Test 10: the same around one tooth.
figure: fields_widths.png — Test 11: comb fields at four Gaussian widths.
figure: widths_combs.png — Test 11: combs after the combined loop at each width.
figure: matched.png — Test 12: morph field alone and with the scaling fields, in one unit.
figure: alaska.png — Test 12: Alaska, input outline over three results.
figure: history_world.png — Test 12: world area error per iteration.
figure: matched_world.png — Test 12: world, input and converged result.
figure: shares_synthetic.png — Test 14: synthetic cases.
figure: shares_world.png — Test 14: world after 2000 iterations.
figure: gfield_combs.png — Test 15: combs with the spatial field.
figure: grid_world.png — Test 16: world on the 1024-cell grid, with and without the field.
figure: push_world.png — Test 17: world with and without the push apart.
figure: push_small.png — Test 17: synthetic cases with and without the push apart.
figure: ls_small.png — Test 18: blended fields against least-squares translations.
figure: room.png — Test 19: uneven source on squares and combs.
figure: ls_world.png — Test 20: world with least-squares translations.
figure: cancel.png — Test 21: combs at several blend widths.
figure: elastic_rot.png — Test 22: stiffness-weighted solve.
figure: elastic_blend.png — Test 23: stiff solve with the blend's strain.
figure: push_width.png — Test 24: push apart with wide blends.
figure: elastic_land.png — Test 25: stiffer land next to another group.
figure: region.png — Test 27: coast scaling fields for Canada and Russia.
figure: region_islands.png — Test 28: island treatments for the coast field.
figure: rates.png — Test 29: region factors about the group center.
figure: x4.png — Test 30: US and world at blend width x1 and x4.
figure: gstep.png — Test 31: the library's loop with the three solver inputs.
figure: taiwan.png — Test 32: East Asia with the three solver inputs.
figure: sphere.png — Test 33: the component flow on the sphere.
figure: africa.png — Test 34: southern Africa with the two scaling fields on the sphere.
figure: follow.png — Test 36: nearby landmasses riding along.
figure: flat_follow.png — Test 37: polygon groups and riding along on the flat world map.
figure: half_world.png — Test 38: scaling strength 0.5 on the world map.
figure: components.png — Test 39: components today, by contact and by the planned rule.
figure: p1_world.png — Test 41: world at 256, 512 and 1024 cells, library against flow with full and delivered share.
figure: p1_us.png — Test 41: the same for the US.
figure: comp_synthetic_1024.png — Test 43: synthetic cases with both blend widths.
figure: comp_parts_1024.png — Test 43: without riding along and without the push.
figure: comp_share_1024.png — Test 43: strength 1 and 0.5.
figure: comp_delivered_1024.png — Test 43: full and delivered share.
figure: comp_degenerate_1024.png — Test 44: zero values and tiny regions.
figure: p1_sphere.png — Test 45: sphere at 256 and 512 cells.
figure: p1_counties.png — Test 46: US counties.
figure: p1_prescale.png — Test 47: pre-scaling with components from regions and from polygons.
figure: fields_loop.png — Test 7: one iteration of the combined loop on the combs, and the normal morph field.
figure: combined2.png — Test 8: morph only, pre-scaling then morph, and the combined loop.
figure: gated.png — Test 9: the combined loop with scaling turned down where it conflicts.

## Test 49: density field from the closed outline of the land

**Hypothesis.** A velocity field from a simpler outline (water gaps narrower than 2r filled with the density of the
nearest region), moving the input's vertices, avoids the thinning of intricate coasts and island groups.

**Test.** The library's morph with only the density field changed. World at 512 and 1024 cells with r = 100, 300 and
1000 km; US at 512 cells with r = 50, 150 and 400 km; 2000 iterations. `run_outline.py`, `fig_outline.py`.

**Result.** Canada's shape score rises from 0.11 to 0.28 (r = 300 km, 1024 cells) and its Arctic islands stay closer
together; Greenland rises from 0.00 to 0.14 at r = 1000 km, where Japan falls from 0.53 to 0.44. Threads remain. Alaska
in the US stays at 0.01 to 0.03. No world run converges, as without the outline.

![Outline density](outline.png)

**Conclusion.** Partly refuted. The outline softens thinning at intricate coasts but does not help a landmass that has to
change size much against the sea around it, which is what draws Alaska into threads. Not tried together with component
scaling.

The outline around Alaska (US map, grid cell 39 km). Blue: cells the rasterizer counts as Alaska; orange: water filled
for Alaska. Alaska has to shrink 72 times in area. At the start the filled footprint is 1.03, 1.14 and 1.29 times the
land for r = 50, 150 and 400 km. By the last density recompute no cell is at least half covered by Alaska, so there is no
outline left. `run_outline_ak.py`.

![Alaska outline](outline_ak.png)

Three densities for the filled footprint: the value over the real land area (as above), the value over the filled area,
and the region's excess over the mean density spread over the filled area. Alaska's shape score is 0.01 to 0.03 with all
three at all radii; every run converges.

![Density scalings](outline_scale.png)

## Test 50: convex hulls as the outline

**Hypothesis.** The closed outline of test 49 follows Alaska's arms and leaves them as they are; each region's convex
hull is a simpler outline.

**Test.** Water inside a region's convex hull gets that region's density; other regions' land is not touched, and where
hulls share water the smaller hull wins. The hulls follow the current geometry. US at 512 cells, world at 1024, the same
three densities as above. `run_hull.py`.

**Result.** US, value over the land area: converges, mean error 0.24% (library 1.50%), Alaska's shape score 0.49
(library 0.03), Florida 0.71 (0.57). Alaska's mainland stays compact; the Aleutians and the panhandle remain long thin
arms. World: Canada 0.28 (0.11), mean error 1.24% (2.09%), stalls after 590 iterations. With the value over the hull
area, or the excess spread over the hull, both maps stall (US mean error 26% and 6.6%).

![Convex hulls](outline_hull.png)

![Alaska's hull during the morph](outline_hull_ak.png)

**Conclusion.** Confirmed for Alaska's mainland and partly for coasts elsewhere. The arms stay, and the world does not
converge. Only the value over the real land area keeps the targets right. Not tried with component scaling.

## Test 51: a buffer around Alaska's hull

**Hypothesis.** A hull with room around the island arms shortens them.

**Test.** US at 512 cells with every region's hull filled and Alaska's hull buffered by 150, 300 and 600 km, or by 10, 25,
50 and 100% of the square root of its area. Value over the land area. Length: the diagonal of Alaska's bounding box over
the square root of its area (3.1 before the morph). `run_hull_buffer.py`.

**Result.** All converge. With a larger buffer Alaska's arms are shorter (length 11.7 without buffer, 6.1 at 300 km, 3.7 at
100%) and its shape score higher (0.49, 0.53, 0.60). The buffered area is filled with Alaska's very low density and
shrinks as a whole, so it draws the Pacific Northwest toward Alaska into a long point; the contiguous states' score falls
from 0.72 to 0.66 at 100%. Spreading the excess over the buffered area instead stalls (mean error 6.6 to 6.8%) and gives
about the same shapes.

![Buffers, Alaska](outline_buffer_ak.png)

![Buffers, US](outline_buffer.png)

**Conclusion.** Confirmed for Alaska, at the cost of the neighbors.

## Test 52: what velocity field an outline gives, and a disk as the outline

**Hypothesis.** The field of a large outline approaches a scaling of the landmass. A uniform region gives an even
contraction only if it is a disk; an elongated one contracts more across than along.

**Test.** A linear field is fitted to the initial velocity on Alaska's land; a scaling has no residual and contracts
evenly along both axes. US at 512 cells with Alaska's outline: none, its convex hull, the hull plus 600 km, the smallest
disk around it, and the disk with the density smoothed by 100 km. The other states keep their hulls. `run_hull_field.py`.

| Alaska's outline | Contraction, ratio of the two axes (1: even) | Non-linear part of the field | Alaska's shape score | Arm length (3.1 before) | Contiguous states' score |
| --- | --- | --- | --- | --- | --- |
| none | 0.78 | 41% | 0.03 | 20.0 | 0.72 |
| hull | 0.70 | 16% | 0.49 | 11.7 | 0.72 |
| hull + 600 km | 0.74 | 7% | 0.56 | 4.6 | 0.69 |
| disk | 0.91 | 1% | 0.87 | 3.1 | 0.71 |
| disk, smoothed | 0.91 | 1% | 0.81 | 3.2 | 0.71 |

All converge.

![Disk outline](outline_disk.png)

**Conclusion.** Confirmed. With a disk the field on Alaska is close to a scaling, and Alaska keeps its shape. Smoothing
does not help here. Alaska is far from all other land; a map with landmasses close together is not tested.

## Test 53: circles as the outline of every region

**Hypothesis.** With a circle around every region, cut where it covers other land, the morph keeps shapes better.

**Test.** For the density field only: the smallest circle around each region (or each landmass), land unchanged, the
smaller circle where two share water, value over the land area. US at 512 cells, world at 1024, synthetic shapes at 512.
`run_circles.py`.

**Result.** US (circle per region): converges, mean error 0.26% (library 1.50%), Alaska 0.68 (0.03), Florida 0.70 (0.57),
contiguous states 0.71 (0.72). Synthetic shapes: all converge; the island string and the lone squares keep their shapes
better than the library, the combs and the nested shapes come out about as the library draws them. World: stalls (max
error 1930%, 8 invalid; library 379% and 5). Canada 0.40 (0.11) and Greenland 0.19 (0.00), but Japan 0.28 (0.53), and
the continents are drawn stretched north to south. Circles per landmass do no better. Regions that reach far (Antarctica,
Russia, countries with overseas parts, Hawaii in the US) get circles that cover a large part of the map.

![Circles, maps](circles_maps.png)

![Circles, synthetic shapes](circles_synthetic.png)

**Conclusion.** Partly confirmed: it works where regions have room, and not on the world map. Circles per polygon or per
group of nearby polygons, which would avoid the very large circles, are not tested.

## Test 54: circle outlines with limits on extent and size

**Hypothesis.** One circle per cluster of nearby polygons, with the filled water kept near the land, avoids the harm of
the very large circles of test 53.

**Test.** Each region's polygons are linked when the gap is below 0.04 x sqrt(total land area) and each cluster gets the
smallest circle around it. Filled water stays within reach x sqrt(cluster area) of the cluster's coast; reach: none, 1.0,
0.5, 0.25, and 0.1 on the world. `run_circles_limits.py`, `run_circles_converge.py`.

**Result.** US, all converge (library mean error 1.50%, Alaska 0.03): no reach limit 0.28% and 0.73; reach 1.0 0.16% and
0.69; 0.5 0.17% and 0.50; 0.25 0.25% and 0.42. World with the stall rule: all stall, max error 1930% (circle per region),
780% (per cluster), 260, 130 and 30% at reach 1.0, 0.5, 0.25. World without the stall rule, up to 3000 iterations:

| Grid | Today | Reach 0.25 | Reach 0.1 |
| --- | --- | --- | --- |
| 512 | not converged, max 660%, 25 invalid | not converged, max 740%, 4 invalid | converged after 1639, 7 invalid |
| 1024 | not converged, max 208%, 9 invalid | converged after 715, 5 invalid | converged after 480, 4 invalid |

Canada 0.11 (today) and 0.27; Japan 0.53 and 0.59 at reach 0.1. Threads at the Arctic islands and Antarctica remain.

![Limits, world](circles_limits_world.png)

![Limits, US](circles_limits_us.png)

![World without the stall rule](circles_converge.png)

**Conclusion.** Confirmed: with limits the world map converges. One reach does not suit both maps: the crowded world wants
a small one, Alaska a large one.

## Test 55: circle reach that depends on the room around it, against scaling

**Hypothesis.** A circle that may fill water only where its own landmass is much closer than any other gives isolated
landmasses a large outline and crowded ones a small one.

**Test.** A water cell of a cluster's circle is filled if its distance to the cluster's coast is at most q times its
distance to any other landmass (connected land cells), or within 0.1 x sqrt(cluster area) of the coast. q = 0.25, 0.5
and 1. Against today's morph, the fixed reach 0.1 of test 54 and the scaling prototype. US at 512, world at 512 and 1024
without the stall rule (3000 iterations), synthetic shapes at 512. `run_room.py`, `fig_room.py`.

**Result.**

| | Today | Reach 0.1 | Room q=0.5 | Scaling |
| --- | --- | --- | --- | --- |
| US: Alaska shape score | 0.03 | 0.29 | 0.69 | 0.85 |
| US: contiguous states | 0.72 | 0.72 | 0.71 | 0.66 |
| World 1024: converges | no | yes | yes | yes |
| World 1024: mean error | 1.74% | 0.21% | 0.08% | 1.23% |
| World 1024: Canada, Greenland | 0.11, 0.00 | 0.27, 0.06 | 0.34, 0.02 | 0.20, 0.52 |
| World 1024: Japan, Australia | 0.53, 0.31 | 0.59, 0.31 | 0.35, 0.20 | 0.58, 0.94 |
| World 1024: time | 12 s (3000 it) | 5 s | 28 s | 16 s |

q = 0.5 draws the world stretched north to south. All three q converge at 512; at 1024 only q = 0.5 does (max error 145%
at 0.25 and 660% at 1). The synthetic shapes converge with q = 0.5 and 1 and look about as today.

![Room-dependent reach against scaling](room_compare.png)

**Conclusion.** Refuted on the world map: the room rule keeps Alaska but distorts the layout and is sensitive to q. The
harm of a large outline there is its pull, which room between landmasses does not limit. A small fixed reach is the
robust variant; it does little for isolated landmasses.

## Test 56: domain proportions, and a compensating ring around each circle

**Hypothesis.** (a) Large outlines stretch the world north to south because the periodic domain of the solver is wide and
flat. (b) Taking each circle's extra density out again in a ring around it keeps the field inside the circle (Gauss's
law) and removes most of its pull on other land.

**Test.** Circle per cluster, no reach limit, at 512 cells without the stall rule, on the default domain and on a square
one. Ring: the extra density of the filled water is subtracted from the water between radius R and sqrt(2) R.
`run_screen.py`.

**Result.** (a) The square domain changes little: South America's height over width is 1.77 and 1.68 (input 1.71, today
2.39), and the maps look alike. The map as a whole is taller than today's on both domains. (b) US: the ring improves
everything, Alaska 0.73 to 0.77, Florida 0.67 to 0.72, contiguous states 0.71 to 0.72 (today's value), and the West
Coast is no longer drawn toward Alaska. World: Australia 0.25 to 0.54, but holes open in the water, countries are
pinched, and there are more invalid regions (12 and 20 against 10 and 16). There the rings are largely covered by land,
and the whole compensation falls on the few free cells.

![Domain and ring, world](screen_world.png)

![Domain and ring, US](screen_us.png)

**Conclusion.** (a) Refuted. (b) Confirmed where the ring is open water, not on the world map as built.

## Test 57: a circle only where it can be cancelled and where it helps

**Hypothesis.** Circles limited to (1) clusters whose compensating ring is mostly open water and (2) clusters that must
change size by a factor of 2 or more and fill less than half of their circle keep the gain for isolated regions and drop
the harm of the other circles.

**Test.** Every other cluster gets a rim of reach 0.1 and no ring. A cluster also needs an area of at least 4 x 4 cells.
The choice is made once, on the input. Island groups of one region are linked into one cluster when their gap is small
against their size. A third limit, added after the first two failed on the world map: a ring must stay clear of accepted
circles and lie inside the grid, taking clusters in the order of need. `run_gate.py`.

**Result.**

| US, 512 cells | Today | Rim only | Limits 1 and 2 | With clear rings |
| --- | --- | --- | --- | --- |
| Mean area error | 1.50% | 0.39% | 0.24% | 0.26% |
| Alaska, Florida | 0.03, 0.57 | 0.29, 0.63 | 0.72, 0.71 | 0.73, 0.71 |
| Contiguous states | 0.72 | 0.72 | 0.72 | 0.72 |
| Circles | 0 | 0 | 4 | 3 |

| World | Today | Rim only | Limits 1 and 2 | With clear rings |
| --- | --- | --- | --- | --- |
| Converges at 512 | no | yes | no | no (max 736%) |
| Converges at 1024 | no | yes | no (max 33%) | yes |
| Canada, Japan at 1024 | 0.11, 0.53 | 0.27, 0.59 | 0.43, 0.31 | 0.28, 0.30 |
| Circles at 1024 | 0 | 0 | 20 | 8 |

Linking island groups matters for Alaska: 0.42 without it, 0.73 with it. The synthetic shapes converge in every variant.

![Limits, US](gate_us_512.png)

![Limits, world at 1024](gate_world_1024.png)

![Limits, world at 512](gate_world_512.png)

![Limits, synthetic shapes](gate_synthetic_512.png)

**Conclusion.** Confirmed on the US, where 3 circles give nearly the result of circle and ring on every cluster. Refuted
on the world map: the two limits do not converge, the third converges at one of two grids, and neither is clearly better
than the rim alone.

## Test 58: how much of the north-south stretching comes from Antarctica's circle

**Hypothesis.** Antarctica is drawn several times wider than it is on the globe, so its circle is very large and pushes
the rest of the world north and south.

**Test.** World at 512 cells without the stall rule, circle per cluster with and without a ring, with and without
Antarctica's circle. Measure: north-south spread of the land over its east-west spread, Antarctica left out.
`run_antarctica.py`.

**Result.** Input 0.54, today 0.50. Circles 0.91, without Antarctica's circle 0.68. Circles with ring 0.59, without it
0.55. The runs without the circle do not converge (max error 377% and 1376%), so their numbers are indicative.

![With and without Antarctica's circle](antarctica.png)

**Conclusion.** Confirmed: that circle accounts for most of the stretching. Today's solver does not stretch the map.

## Test 59: a uniform anisotropic velocity field

**Hypothesis.** Weighting the two directions of the solver differently counters the stretching.

**Test.** Input stretched north-south by s, morphed, squeezed back, which keeps every area target. "Shapes" is the
area-weighted median change of the height/width ratio of the largest polygons (1 = unchanged). World at 512 cells without
the stall rule. `run_aniso.py`.

**Result.**

| | s = 1 | s = 1.5 | s = 2 |
| --- | --- | --- | --- |
| Today: layout, shapes, max error | 0.50, 1.10, 660% | 0.47, 0.95, 233% | 0.46, 0.84, 154% |
| Rim only: layout, shapes, max error | 0.55, 1.15, 10% | 0.52, 0.95, 6% | 0.49, 0.84, 9% |
| Rim only: Canada, Australia | 0.28, 0.31 | 0.44, 0.45 | 0.44, 0.46 |
| Circles: layout, shapes, max error | 0.91, 1.81, 9% | 0.74, 1.23, 6% | 0.64, 1.04, 103% |

![Uniform anisotropy](aniso.png)

**Conclusion.** A factor of 1.5 reduces the stretching of the circles and improves the rim-only result (Canada,
Australia, mean error 0.43% to 0.15%). It does not remove the stretching of the circles. One map and one grid; the
projection's distortion varies over the map (test 60), so a single factor cannot correct it.

## Test 60: the projection's local distortion on the world map

**Test.** Axis ratio of the image of a small circle on the globe in Equal Earth, at longitudes 0, 90 and 150.

| Latitude | Axis ratio | Long axis |
| --- | --- | --- |
| 0 | 1.34 | north-south |
| 40 | 1.01 to 2.01 | north-south at 0, tilted toward the edge |
| 60 | 1.68 to 2.86 | about east-west |
| 75 | 4.6 to 5.3 | east-west |

The world case of this study is loaded in Mollweide, not Equal Earth. Its axis ratios are 1.23 at the equator, 1.0 to
2.7 at 40, 1.4 to 4.7 at 60 and 2.2 to 8.4 at 75 degrees.

**Conclusion.** The distortion changes in size and direction with position. Correcting it needs a position-dependent
anisotropy, which is the same as solving the flow on the globe; sphere mode does that. Not run on these cases.

## Test 61: flow in a conformal projection with area weights

**Hypothesis.** In a conformal projection, flow on the globe needs only a position-dependent weight w (globe area per map
area): the Poisson source becomes w (rho - rho0) and the velocity is divided by w. The result projected to an equal-area
map then has the target areas.

**Test.** World in Mercator, w = cos(latitude)^2, clipped at 85 degrees, result inverse-projected and drawn in Equal
Earth. Baseline: the same input in Equal Earth without weights. Both are the library's flat loop, the weighted one patched
at three points (areas, density, velocity). No outlines, no stall rule, 3000 iterations at most. Not compared with sphere
mode. `run_conformal.py`.

**Result.**

| | Equal-area, 512 | Mercator, 512 | Equal-area, 1024 | Mercator, 1024 |
| --- | --- | --- | --- | --- |
| Converges | no | yes (1799 it) | no | yes (1949 it) |
| Mean error | 2.17% | 0.48% | 1.72% | 0.40% |
| Max error | 960% | 7.8% | 348% | 3.0% |
| Invalid regions | 19 | 2 | 8 | 2 |
| Canada, Japan | 0.15, 0.53 | 0.12, 0.43 | 0.14, 0.49 | 0.10, 0.44 |

Errors are measured on the final Equal Earth polygons.

![Conformal with weights against equal-area](conformal_512.png)

**Conclusion.** Confirmed for the areas, and the world converges without outlines. The shapes of the regions that
collapse (Canada, Greenland, Antarctica) do not improve. Why it converges is not tested; a likely cause is that Mercator
draws the thin polar land several times larger on the grid, which in turn gives the tropics fewer cells.

## Test 62: is the flow in sphere mode isotropic

**Hypothesis.** Sphere mode rasterizes on a longitude-latitude grid. Its cells get narrower east-west toward the poles (at
60 degrees half as wide as high, at 80 degrees about a sixth), so the discretized flow could depend on direction.

**Test.** Two equal circles on the globe, antipodal, one growing to 1.8 times its area and one shrinking to a fifth, so
that the field around either is rotationally symmetric in the continuum. North-south over east-west spread of each result
in an equal-area projection centered on it (1 = no stretching). `carto-flow` main. `run_sphere_iso.py`.

**Result.** Grown circles: 0.996 to 1.001 everywhere. Shrunk circles become taller than wide toward the poles:

| Shrunk circle | 0 | 45 | 60 | 70 | 78 degrees |
| --- | --- | --- | --- | --- | --- |
| radius 4, grid 256 | 1.001 | 1.041 | 1.060 | 1.076 | 1.087 |
| radius 4, grid 512 | 1.002 | 1.018 | 1.025 | 1.028 | 1.029 |
| radius 10, grid 256 | 1.002 | 1.016 | 1.023 | 1.025 | 1.019 |
| radius 10, grid 512 | 1.002 | 1.008 | 1.010 | 1.010 | 1.008 |

![Circles in sphere mode](sphere_iso.png)

The seam at latitude 78 is the circle split where it grows over the pole.

**Conclusion.** Confirmed, and small: the stretching grows with latitude and shrinks with the size of the region in
cells. Not tested: larger area changes, and shape measures other than north-south against east-west.

## Test 63: is a corrected flat flow faster than sphere mode

**Hypothesis.** Flat maps are enough faster than sphere mode that correcting their distortion is worth the work.

**Test.** Wall time including the output polygons, best of two, 16 cores, `carto-flow` main, no stall rule, at most 3000
iterations. World: 177 countries (`run_speed.py`). Country: contiguous US states, population (`run_speed_us.py`). The
weighted Mercator flow is the prototype of test 61, whose hooks are not optimized.

**Result.**

| World | Converges | Iterations | Time | Per iteration | Max error |
| --- | --- | --- | --- | --- | --- |
| Flat equal-area, 512 | no | 3000 | 3.4 s | 1.1 ms | 961% |
| Flat equal-area, 1024 | no | 3000 | 8.8 s | 3.0 ms | 348% |
| Flat Mercator weighted, 512 | yes | 1799 | 4.6 s | 2.5 ms | 9.8% |
| Sphere, 256 | yes | 2320 | 5.9 s | 2.5 ms | 9.5% |
| Sphere, 512 | yes | 1462 | 4.4 s | 3.0 ms | 9.9% |

| Contiguous US | Iterations | Time | Max error |
| --- | --- | --- | --- |
| Flat, 256 | 112 | 0.3 s | 0.8% |
| Flat, 512 | 214 | 0.6 s | 9.2% |
| Sphere, 512 | 59 | 0.7 s | 9.0% |
| Sphere, 1024 | 101 | 1.1 s | 6.4% |

A flat grid of n cells (margin included) has about the resolution on land of a sphere grid of n/2 cells on the world, and
of about 3n on the US.

**Conclusion.** Refuted for the world, where sphere mode converges in a similar time and the flat flow does not. For one
country the flat flow is 2 to 4 times faster, under a second here, and the projection's distortion is small there. Not
measured: inputs with many more vertices, such as counties.

## Test 64: outlines in the density field against the scaling velocity field, in sphere mode

**Hypothesis.** The divergence of the blended scaling field, added to the density, does the work of the scaling field:
for a field w v (window times uniform scaling with divergence S) the source is S w + v . grad w, an outline and a
compensating rim. It needs no push and is cheaper.

**Pass criteria, set before the run.** Converges at 256 and 512 cells; Alaska and Greenland kept at least as well as by
the scaling field; at most 1.5 times the time of plain sphere mode.

**Test.** World (population) and US states with Alaska. S is the region's rho - rho0, on clusters of its polygons of at
least 100 000 km2. Variants: spherical caps; caps with an equal-area compensating ring; the blend around the land's own
shape, with the scaling field's width or half the square root of the cluster area, linear or log input, on water only or
also on other regions' land. The scaling field is the sphere prototype of tests 34 to 36 (full share, with push and
riding along; the delivered share has not been run on the sphere). No stall rule, 3000 iterations at most.
`run_sphere_outline.py`, `fig_sphere_outline.py`. Scores compare each shape in a projection centered on it.

**Result.**

| World, 512 | Converges | Time | Greenland | Australia | Canada | Antarctica |
| --- | --- | --- | --- | --- | --- | --- |
| Plain | yes | 4.4 s | 0.00 | 0.27 | 0.14 | 0.00 |
| Scaling field | yes | 24.3 s | 0.46 | 0.91 | 0.24 | 0.46 |
| Caps | yes | 3.1 s | 0.05 | 0.57 | 0.48 | 0.49 |
| Caps with ring | yes | 3.0 s | 0.20 | 0.56 | 0.35 | 0.68 |
| Blend, scaling width | yes | 6.8 s | 0.24 | 0.47 | 0.47 | 0.03 |
| Blend, wide | yes | 17.1 s | 0.11 | 0.45 | 0.47 | 0.01 |

| US, 512 | Converges | Time | Alaska | Florida | California |
| --- | --- | --- | --- | --- | --- |
| Plain | yes | 1.0 s | 0.03 | 0.55 | 0.55 |
| Scaling field | yes | 8.9 s | 0.69 | 0.65 | 0.52 |
| Caps | yes | 2.6 s | 0.67 | 0.58 | 0.75 |
| Caps with ring | yes | 2.3 s | 0.81 | 0.72 | 0.71 |
| Blend, scaling width | yes | 2.0 s | 0.37 | 0.57 | 0.52 |
| Blend, wide | yes | 2.7 s | 0.45 | 0.63 | 0.57 |

- At 256 cells on the world Greenland is 0.54 with the scaling field and at most 0.13 with any density variant. Plain
  sphere takes 7.8 s, the ring variant 2.2 s, the scaling field 19.7 s.
- Caps without a ring fail at 256 (a hole comes to enclose both poles). The scaling field fails the same way on the US
  at 256.
- Caps with a ring on the US draw the northwestern states into a long tail toward Alaska; the scores above do not show it.
- The blend added on other regions' land as well fails or does not converge on the world (equivalent of the scaling
  field: max error 6450%, overlap 9 to 29%), and is no better on the US.
- Overlap of the other variants is at most 0.01%, without any push.

![World, 512](spheroutline_world_512.png)

![US, 512](spheroutline_us_512.png)

![World, 256](spheroutline_world_256.png)

![US, 256](spheroutline_us_256.png)

**Correction (test 65).** These variants scale each region's clusters at the region's own rate. The scaling field scales
each whole landmass at one rate, so none of them, "equivalent" included, was its density form. Test 65 uses the true one.

**Conclusion.** Refuted: Greenland fails on the world map at both grids. The density form carries only the divergence of
the blended field, not the rigid motions, and what it adds on a neighbor's land changes what the solver asks of that
neighbor. The density variants are faster than the scaling field and need no push.



## Test 65: the part of the scaling field a density cannot carry

**Hypothesis.** The scaling field and its density form (its divergence) differ mainly by the push.

**Test.** On the sphere, the scaling field at the start is split into the velocity the solver gives back for its divergence
and the rest, with and without push and riding along. Then the morph is run with only the first part, without the push, and
without push and riding along. A check: a solver field sent through the divergence and the solver returns unchanged.
`run_fields.py`.

**Result.** Root mean square of the part a density cannot carry, relative to the field:

| | World, on land | World, everywhere | US, on land | US, everywhere |
| --- | --- | --- | --- | --- |
| Scaling field as used | 0.30 | 0.43 | 0.45 | 0.65 |
| Without push and riding along | 0.26 | 0.39 | 0.39 | 0.62 |

| Morph at 512 cells | Greenland | Australia | US Alaska | US Florida |
| --- | --- | --- | --- | --- |
| Scaling field | 0.46 | 0.91 | 0.69 | 0.65 |
| Only what its density carries | 0.20 | 0.53 | 0.23 | 0.51 |
| Without the push | 0.56 | 0.84 | 0.54 | 0.65 |
| Without push and riding along | fails | fails | 0.04 | 0.63 |

"Fails": a hole comes to enclose both poles. Overlap is 0.0% in every run that finished, with and without the push. Gaps
and narrow straits were not measured.

![Fields, world](fields_density_world_512.png)

![Fields, US](fields_density_us_512.png)

![Morphs, world](fieldmorph_world_512.png)

![Morphs, US](fieldmorph_us_512.png)

**Conclusion.** Refuted. Removing the push changes the difference little. It comes mainly from the fade-out of the scaling
around land that is not round: a density says only how much area each cell must gain or lose, and the solver moves it with
the field that has no rotation, which for elongated land is not a uniform scaling. That part carries much of the shape
keeping. The push matters little here; riding along matters.

## Test 66: one fit of the landmasses' motions in place of push and riding along

**Hypothesis.** Push and riding along are both choices of how each landmass moves rigidly while it scales. One rule can make
that choice: the water between facing coasts stretches no more than the land around it.

**Test.** Each landmass scales about its center and gets one rigid rotation of the sphere. All rotations come from one
linear least-squares problem (3 unknowns per landmass): between facing coast points the relative velocity should equal the
area-weighted rate of the two landmasses times their separation, counted per unit of gap, small landmasses following large
ones. Each landmass is also held in place as strongly as a coast one reach away would hold it. One length, the reach.
Replaces the push and riding along of the sphere prototype; scaling and blend unchanged. `run_motion.py`.

**Result, 512 cells.**

| World | Alaska | Greenland | Australia | Japan | Antarctica | Time | Gaps closed |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Push and riding along | 0.18 | 0.46 | 0.91 | 0.53 | 0.46 | 24 s | 2 of 20 |
| Fit, reach 2000 km | 0.63 | 0.65 | 0.90 | 0.55 | 0.85 | 37 s | 2 of 20 |
| Fit, reach 500 km | 0.01 | 0.65 | 0.80 | 0.50 | 0.94 | 24 s | 2 of 20 |

| US | Alaska | Hawaii | Florida | Time |
| --- | --- | --- | --- | --- |
| Push and riding along | 0.69 | 0.37 | 0.65 | 8 s |
| Fit, reach 2000 km | 0.75 | 0.27 | 0.66 | 16 s |
| Fit, reach 500 km | 0.84 | 0.53 | 0.64 | 11 s |
| Neither | 0.04 | 0.54 | 0.63 | 8 s |

All converge, with no overlap. At 256 cells: with reach 2000 km the fit fails on the world and the US (a hole comes to
enclose both poles); with 500 km it converges on the world (20 s) and not on the US. Push and riding along converge on the
world and fail on the US at 256.

![One fit, world](motion_world_512.png)

![One fit, US](motion_us_512.png)

**Conclusion.** Confirmed at 512 cells: one rule replaces the two and keeps shapes at least as well. Not settled: the reach,
the failures at 256 cells, the speed (unoptimized Python), and interlocking shapes, which were not run.

## Test 67: the test shapes, and the 256-cell failures

**Hypothesis.** The failures at 256 cells come from a blend narrower than a grid cell, not from the fit.

**Test.** The prototype's width, 0.773 x 0.02 x sqrt(total area), is 47 km on the US (a cell is 156 km at 256 cells, 78 km
at 512), 33 to 42 km on the test shapes, and 188 km on the world. Three widths compared on the flat test shapes moved onto
the globe (`run_motion_synth.py`) and on both maps: the prototype's, one from the typical region size, and the prototype's
but at least 1.5 cells.

| Width | Test shapes, 512 cells | Maps at 256 cells |
| --- | --- | --- |
| From total area | Run; island string thins to slivers, two invalid regions on the combs | US fails for both methods |
| From region size (0.17 to 0.56 Mm) | Nested and island-in-a-bay lose their shape (lowest 0.14 and 0.27) | All converge |
| From total area, at least 1.5 cells | All converge, island string intact, no invalid region except one in the string | All converge |

With the floor, fit at 2000 km reach against push and riding along, lowest shape score per case (1 = unchanged):

| Case | Push and riding along | Fit |
| --- | --- | --- |
| Island in a bay | 0.61 | 0.72 |
| Nested | 0.54 | 0.57 |
| Interlocking combs | 0.19 | 0.23 |
| Two squares 0.01 apart | 0.97 | 0.98 |
| Island string | 0.64 | 0.58 |

Maps with the floor: every run converges with no overlap. The fit keeps Greenland and the US Alaska better than push and
riding along at both grids, and Japan at 256; it is worse on Antarctica at 256 (0.37 against 0.52). Alaska on the world map
scores 0.00 to 0.63 depending on grid and method. The fit takes 1.3 to 2.5 times as long (unoptimized).

![Test shapes, width floor](motion_synth_512_floor.png)

![Maps, width floor](motion_floor_maps.png)

**Conclusion.** Confirmed: with a width of at least 1.5 cells the failures at 256 cells are gone for both methods. The fit is
at least as good as push and riding along on the test shapes apart from the island string. Interlocking combs stay poor with
every method, the plain morph included.

## Test 68: the thread from Russia's eastern cape to Alaska

**Observation.** On the world map the single fit draws a hairline from Russia's cape to Alaska; push and riding along do not.

**Test.** Three guesses at the cause, world at 512 cells: the fit holding the Bering Strait in both directions, the blend
reaching across the strait onto the cape, and St. Lawrence Island. Resisting closing only, disconnecting the two continents,
and blending on water only all leave the thread. Removing St. Lawrence Island from the input removes it (`run_bering.py`).

![Bering Strait](bering_island.png)

**Conclusion.** The thread is St. Lawrence Island, a US island 80 km from Russia's cape, drawn out into a line together with
a strand of the cape. The prototype joins small parts of a region to the region's largest polygon whatever the distance, so
the island moves with the Americas while the blend gives it much of Russia's motion. Why push and riding along do not stretch
it was not checked. The thinness of eastern Siberia itself appears with both methods: Russia shrinks, and scaling acts on
whole landmasses.

## Test 69: a scaling per region on top of the fit

**Hypothesis.** A region that scales about its own center, on top of its landmass's scaling, pulls tips and islands toward
its mainland. Success: Russia's eastern cape pulls back, Canada and Russia improve, and overlap and invalid geometry do not
rise.

**Test.** Every region scales about its own center at its own rate less its landmass's, fading to nothing over 500 km toward
the borders it shares with other regions (`country=500e3`). Small polygons go with the region's largest polygon in the same
landmass, others scale about their own center. The fit is unchanged (one rotation per landmass) and sees this field as part
of how each coast moves. Sphere mode, width floor, `run_country.py`. Flat versions of the idea: tests 27 to 29.

**Result.** Shape of each region's largest polygon (1 = unchanged).

| World, 512 cells | Fit | Fit + region scaling |
| --- | --- | --- |
| Russia | 0.23 | 0.28 |
| Canada | 0.27 | 0.37 |
| United States | 0.73 | 0.80 |
| India | 0.69 | 0.61 |
| Japan | 0.66 | 0.59 |
| Russia's reach east of 180 degrees | 31 degrees | 0 degrees |
| Regions better / worse by 0.05 (of 177) | | 33 / 14 |
| Invalid geometries, overlap | 0, 0.00% | 3, 0.04% |
| Time | 38 s | 229 s |

At 256 cells: 49 better and 18 worse, one invalid geometry, cape from 31 to 10 degrees. US (52 regions): 4 to 7 better, 2
worse (Florida 0.70 to 0.60 at 256), no new invalid geometry. Test shapes: unchanged, except the island string (lowest 0.58
to 0.67). The thread across the Bering Strait is gone.

![Fit with and without a scaling per region](country_scaling.png)

**Conclusion.** Partly confirmed. The cape pulls back and Canada, Russia and the US improve. The criterion on invalid
geometry fails on the world map, some regions get worse (India, Japan, Florida), and the unoptimized code takes up to six
times as long. A thin line remains near 80 degrees north; it was not traced.

## Test 70: the fit weighted by coast length

**Problem.** The fit counts every fourth vertex of a landmass equally, borders between its own regions included. A detailed
coastline therefore weighs more than a smooth one of the same length, and inland vertices dilute the coast.

**Test.** `weighting="coast"`: coast vertices only, each weighted by the coast length next to it. Compared with the vertex
weighting on both maps and the test shapes. A second input adds vertices every 10 km on one side of a meridian without
changing any shape (world: 38,605 to 73,167 vertices), `run_weighting.py`. The US map already has no edge longer than 10 km,
so it says nothing about the extra vertices.

**Result.** Movement of region centers caused by the extra vertices, world map:

| Grid | Weighting | Median | 90th percentile | Largest |
| --- | --- | --- | --- | --- |
| 512 | per vertex | 108 km | 233 km | 251 km |
| 512 | by coast length | 14 km | 21 km | 32 km |
| 256 | per vertex | 121 km | 239 km | 605 km |
| 256 | by coast length | 79 km | 119 km | 137 km |

Changing the weighting moves region centers by a median of 175 km on the world map at 512 cells (232 at 256) and 15 km on the
US (6 at 256). Shapes stay the same: mean score within 0.001, at most 4 regions differ by more than 0.05. Test shapes are
nearly unchanged. Invalid geometries on the US at 512 cells go from 1 to 3. Runs take 1.4 to 1.8 times as long, since all
coast vertices are used in place of every fourth.

![Vertex weighting and coast-length weighting](weighting.png)

**Conclusion.** Coast-length weighting removes most of the dependence on the number of vertices at 512 cells and part of it
at 256. What remains at 256 was not traced; one other place counts vertices, the factor that corrects each landmass's area
growth for its angular size.

## Test 71: the growth factor averaged over area

**Problem.** Each landmass's scaling is multiplied by a factor that corrects its area growth for its angular size. The factor
averaged over vertices, so it depended on how finely the input is digitized (test 70).

**Change.** The mean is over the landmass's area (`spread_rule="area"`, now the default).

**Test.** US, coast-length weighting, with and without vertices added every 2 km west of 100 W (50,088 to 81,986),
`run_spread.py`.

**Result.** The factor of the largest landmass is 2.061 over vertices and 2.042 over area, and over area it is identical with
and without the extra vertices. Shapes, overlap and invalid geometries are unchanged. Movement of region centers caused by
the extra vertices:

| Run | Median, 512 cells | Median, 256 cells |
| --- | --- | --- |
| Factor over vertices | 25 km | 13 km |
| Factor over area | 32 km | 4 km |
| Plain sphere mode | 0 km | 0 km |

**Conclusion.** The factor no longer depends on the vertices. A smaller dependence remains in the scaling and fit (up to
63 km at 512 cells) and was not traced; plain sphere mode has none.

World map at 512 cells with the new factor: converges, no invalid geometry, no overlap, 56 s. Against the old factor, region
centers move a median of 37 km (largest 161 km) and no shape score changes by more than 0.05. The extra vertices now move
centers a median of 18 km, 147 km at most (old factor: 14 km, 32 km), so the fix did not reduce the remaining dependence
here.

![World, before and after the factor fix](latest_world_512.png)

## Test 72: the fit on flat maps

**Hypothesis.** On a flat map the single fit is at least as good as push and riding along, and the reach can be a fraction of
the map's extent.

**Test.** In the flat prototype (`gcomp.py`, `motion="fit"`) each landmass gets one shift, from coast points at equal
distances along its coast. Blend width from the total land area, at least 1.5 cells. Reach 0.163 and 0.65 times the square
root of the total land area (2000 km on the world and on the US respectively). World (Mollweide), US and the test shapes,
`run_flatfit.py`.

**Result.**

| Map, cells | Variant | Status, largest area error | Mean shape | Time |
| --- | --- | --- | --- | --- |
| US, 512 | plain | converged | 0.665 | 1 s |
| US, 512 | push and riding along | converged | 0.686 | 6 s |
| US, 512 | fit 0.163 / 0.65 | converged | 0.686 / 0.684 | 8 s |
| World, 512 | plain | stalled, 831% | 0.593 | 3 s |
| World, 512 | push and riding along | converged | 0.628 | 7 s |
| World, 512 | fit 0.163 / 0.65 | converged | 0.624 / 0.621 | 12 / 22 s |
| World, 256 | plain | stalled, 4130% | 0.568 | 1 s |
| World, 256 | push and riding along | stalled, 34% | 0.578 | 15 s |
| World, 256 | fit 0.163 / 0.65 | stalled, 13% / 15% | 0.602 / 0.610 | 30 / 34 s |

At 256 cells the US converges with every variant. World at 512, push against fit 0.163: Greenland 0.65 and 0.76, Australia
0.94 and 0.86, Antarctica 0.81 and 0.40 (fit 0.65: 0.69). Alaska (US, 256) is 0.72 with push and 0.88 with the fit. No
variant overlaps. The test shapes and degenerate inputs converge with every variant and look alike with push and fit; their
shapes were judged by eye. Adding vertices on half of the world moves region centers by a median 6 km at 256 cells and 11 km
at 512 (largest 47 km); the US has no edge to add to.

![World, 512 cells](flatfit_world_512.png)

![World, 256 cells](flatfit_world_256.png)

![US, 512 cells](flatfit_us_512.png)

![Test shapes and degenerate inputs](flatfit_shapes_512.png)

**Conclusion.** Mostly confirmed. The fit matches push and riding along on flat maps, better on some shapes and worse on
others (Antarctica, Australia). The two reaches differ little; 0.163 is faster. The world map at 256 cells converges with no
variant.


## Test 73: the delivered share with the fit and the width floor

**Hypothesis.** Removing only the part of the share that the blended field delivers, in place of the whole share, changes
the result on the plane, in particular the stall of the world map at 256 cells.

**Test.** Flat prototype, blend width from the total land area and at least 1.5 cells, fit (reach 0.163 and 0.65) and push
and riding along, full and delivered share. World and US at 256 and 512 cells, test shapes and degenerate inputs.
`run_delivered.py`.

**Result.** The blended field delivers 0.95 to 1.00 of the size change at the start on the maps and the test shapes (the
interlocking combs: 0.79 to 0.99).

| World, largest area error | Full share | Delivered share |
| --- | --- | --- |
| 256 cells, fit 0.163 (stall rule) | stalled, 12.8% | stalled, 17.2% |
| 256 cells, fit 0.65 (stall rule) | stalled, 14.8% | stalled, 44.7% |
| 256 cells, push (stall rule) | stalled, 33.8% | stalled, 58.9% |
| 256 cells, fit 0.163, no stall rule, 2000 iterations | 12.2% | 11.1% |
| 512 cells, fit 0.163 | converged, 563 iterations | converged, 477 iterations |
| 512 cells, fit 0.65 | converged, 737 | converged, 670 |
| 512 cells, push | converged, 514 | converged, 553 |

| Greenland shape, 512 cells | Full | Delivered |
| --- | --- | --- |
| Fit 0.163 / 0.65 / push | 0.76 / 0.77 / 0.65 | 0.64 / 0.64 / 0.60 |

Mean shape differs by at most 0.001 at 512 cells and 0.013 at 256 (push). The US maps and the test shapes look the same
with both.

![World, 256 cells](delivered_world_256.png)

![World, 512 cells](delivered_world_512.png)

![US, 256 cells](delivered_us_256.png)

![US, 512 cells](delivered_us_512.png)

![Test shapes and degenerate inputs](delivered_shapes_512.png)

**Conclusion.** Refuted. With the width floor nearly the whole share is delivered, so there is little to hold back. The
delivered share does not remove the stall at 256 cells, costs Greenland shape at 512, and needs the scaling field and its
divergence before the solver input. The full share is enough.

## Test 74: a small piece far from its region

**Observation.** On the Hawaii counties every component variant stalls after 50 iterations at 508 to 511% (256 cells) and
about 565% (512); the plain morph converges.

**Cause.** Rule 3 keeps a small separate piece with the region's largest polygon at any distance. The Northwestern Hawaiian
Islands, islets of at most a few km2, belong to Honolulu County and so to Oahu's component, up to 2342 km from its center.
Oahu must grow 7 times. The component's scaling then moves the farthest islet 35 times as fast as any point of the other
components, the step is normalized by the fastest point, everything else barely moves and the stall rule stops the run.

**Test.** Hawaii counties with the piece as its own component (`small="own"` in `gcomp.py`), `run_counties.py`,
`fig_hawaii.py`. A synthetic case: two squares, one of them with a small square 2, 10 and 40 units away, of a side below
and above the blend width, `run_islet.py`. The world map, `run_small.py`.

**Result.**

| Hawaii counties | Attached | Own component |
| --- | --- | --- |
| 256 cells | stalled, 511% | converged, 64 iterations, invalid 0 |
| 512 cells | stalled, 565% | converged, 137 iterations, invalid 0 |

| Synthetic, piece below the blend width, attached | 2 | 10 | 40 units away |
| --- | --- | --- | --- |
| Iterations | 149 | 261 | 374 |
| Piece moved | 1.6 | 4.0 | 13.4 units |

As its own component the piece does not move (at most 0.02) and the runs take 84, 55 and 25 iterations. A piece above the
blend width is a component of its own under rule 3 and behaves the same.

On the world map (Mollweide) rule 3 attaches four pieces across 766 to 34,795 km: part of Fiji and part of Russia across
the edge of the map, another part of Russia and a part of the United States.

| World, largest area error | Attached | Own component |
| --- | --- | --- |
| 256 cells, fit 0.163 | stalled, 12.8% | converged, 9.98% |
| 256 cells, fit 0.65 | stalled, 14.8% | stalled, 37.6% |
| 256 cells, push | stalled, 33.8% | stalled, 35.1% |
| 512 cells, fit 0.163 | converged, mean shape 0.624 | converged, 0.619 |

The plan's replacement rule (attach only if the nearest neighboring land belongs to the same region) would not help on
Hawaii: the neighbors of the far islets are islets of the same county.

The library's pre-scaling with these polygon groups moves the farthest islet 3968 km, as far as today's pre-scaling of
whole regions does, so `"prescale"` is not made worse by rule 3.

![Hawaii counties, whole extent, 256 cells](counties_hawaii_256.png)

![Hawaii counties, main islands](counties_hawaii_main.png)

![Small square at a distance](islet.png)

![World, attached and own component](small_world.png)

**Conclusion.** Rule 3 as it stands can make `"flow"` fail. Making every small piece its own component removes the failure
here. It does not settle the world map at 256 cells, where one of three variants converges and the push variant draws small
components into long loops.

## Test 75: counties and archipelagos

**Test.** Flat prototype with the fit (reach 0.163 and 0.65), push and riding along, and the fit with small pieces as
their own components; blend width from the total land area, at least 1.5 cells, full share. County sets from the bundled
US census and two island groups of the world data, at 256 and 512 cells; all counties of the contiguous states (3108) and
all 3221 at 512. "Log input, one component" puts every polygon in one component: no scaling, only the solver input of the
component modes. `run_counties.py`.

**Result, 512 cells, mean shape** (counties under 0.4 in brackets).

| Case | Components | Plain | Fit 0.163 | Fit 0.65 | Push | Log input, one component |
| --- | --- | --- | --- | --- | --- | --- |
| New England, 67 counties | 4 | 0.556 (12) | 0.541 (18) | 0.541 | 0.540 | 0.531 (19) |
| Washington and Oregon, 75 | 3 | 0.440 (31) | 0.418 (37) | 0.419 | 0.417 | 0.418 (37) |
| Michigan and Wisconsin, 155 | 4 | 0.574 (25) | 0.571 (27) | 0.574 | 0.569 | 0.575 (24) |
| Alaska, 30 boroughs | 13 | 0.470 (7) | 0.405 (16) | 0.403 | 0.394 | 0.396 (15) |
| Caribbean, 7 countries | 7 | 0.714 (1) | 0.953 (0) | 0.954 | 0.953 | 0.707 (1) |
| South-East Asia, 13 countries | 15 | 0.610 (3) | 0.730 (2) | 0.729 | 0.728 | 0.602 (3) |
| Hawaii, 5 counties | 8 | 0.700 | stalled, test 74 | stalled | stalled | |

All runs except Hawaii converge at both grids, with overlap below 0.001%. The component variants take up to 21 s,
against 1 to 2 s. On New England and Washington and Oregon they look like the plain morph. In Alaska they draw the Alaska
Peninsula and the panhandle into threads, which the plain morph does less.

The counties of a whole country are beyond the morph with its default settings, with or without component scaling:

| 512 cells | Plain | Fit 0.163 |
| --- | --- | --- |
| Contiguous states | stalled, 1580%, 398 invalid | stalled, 6110%, 142 invalid, 54 s |
| All 3221 | stalled, 6940%, 71 invalid | stalled after 50 iterations (test 74); with small pieces on their own, the same |

With all 3221 counties, small pieces on their own do not help. The likely reason, not tested: the landmass of mainland
Alaska must shrink to a hundredth and reaches 1578 km from its center, so its scaling moves its ends about as fast as the
Hawaiian islets moved. Without the stall rule, 1000
iterations, neither the plain morph (best 6940%) nor the fit (5420%) converges.

![New England](counties_newengland_512.png)

![Washington and Oregon](counties_pacificnw_512.png)

![Michigan and Wisconsin](counties_greatlakes_512.png)

![Alaska](counties_alaska_512.png)

![Caribbean](counties_caribbean_512.png)

![South-East Asia](counties_seasia_512.png)

![Contiguous states](counties_contiguous_512.png)

![All counties](counties_all_512.png)

**Conclusion.** Component scaling works on archipelagos of countries: islands keep their shape. It does nothing for
counties of a few states, where one landmass holds almost everything, and the county results that differ from the plain
morph come from the solver input, not from the components (the last column; test 76).

## Test 76: the solver input

**Hypothesis.** The log input, not the component scaling, makes the county results worse, and the ratio form of test 31,
which for one component is the library's own input, does not.

**Test.** `inputs="ratio"` in `gcomp.py`: target area over area, divided by the exponential of the region's share, less 1.
Fit with reach 0.163. County sets, island groups, US states and world at 512 cells, test shapes and degenerate inputs at
256 and 512, world and Hawaii also at 256. `run_inputs.py`, `run_inputs_shapes.py`.

**Result, 512 cells, mean shape** (under 0.4 in brackets).

| Case | Plain | Log input | Ratio input |
| --- | --- | --- | --- |
| New England | 0.556 (12) | 0.541 (18) | 0.559 (10) |
| Washington and Oregon | 0.440 (31) | 0.418 (37) | 0.437 (30) |
| Michigan and Wisconsin | 0.574 (25) | 0.571 (27) | 0.582 (28) |
| Alaska | 0.470 (7) | 0.405 (16) | 0.477 (7) |
| Contiguous counties (stalled) | 0.459 | 0.447 | 0.462 |
| Caribbean | 0.714 | 0.953 | 0.951 |
| South-East Asia | 0.610 | 0.730 | 0.734 |
| US states | 0.665 | 0.686 | 0.692 |
| World | 0.593, stalled | 0.624, converged in 563 | 0.619, converged in 451 |

- Invalid counties in Alaska: plain 5, log 14, ratio 6. The threads of the log input are gone.
- Test shapes: same result for both inputs, except the island string (largest error 5.6% log, 8.6% ratio at 512) and the
  region with value 0, where the ratio input gives no invalid region (log: one) and needs 178 iterations against 308.
- World at 256 cells stalls with both (log 12.8%, ratio 21.9%). Hawaii stalls with both (test 74).

Test 31 chose between ratio and log with the input's share removed, on the US and world maps, with push and at 1024 cells.
Test 32 preferred the log form for Taiwan's position and Test 31 recorded that both keep isolated land. Counties were not
part of either.

![Alaska](inputs_alaska_512.png)

![South-East Asia](inputs_seasia_512.png)

![World](inputs_world_512.png)

![Contiguous counties](inputs_contiguous_512.png)

![Test shapes and degenerate inputs](inputs_shapes_512.png)

**Conclusion.** Confirmed. The ratio input keeps what component scaling gains and removes what the log input costs on
counties. With one component it is the plain morph's input, which the requirement "a single component runs the plain
morph" needs. Not tested: the ratio input on the sphere, and with push.
