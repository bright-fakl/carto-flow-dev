---
title: "compact_coverage: how predictable is each parameter"
description: One-at-a-time sweeps of stickiness, strength, coast_weight, allow_split, cut_thin_arms and target_areas on three maps. Stickiness controls how much borders shorten and the coast lengthens, smoothly; it does not control which links are released. The thin-arm step is the main source of unpredictable topology.
kind: exploration
topic: flow
project: carto-flow
status: led-to
related: compact-how-to-pr, compaction, compaction-zc2-pr
date: 2026-12-08 02:10
before: origin/docs/compact-how-to-sweep at 59e4236 (border cost 5 - 4 * stickiness; old mapping 2 - stickiness patched in for comparison)
after: scratch monkeypatches only; the library is unchanged
inputs: equal-area South America (13 regions, 23 start pairs), US states (49, 107 pairs), Europe without Russia (38, 71 pairs). Defaults strength 0.3, coast_weight 30, stickiness 1, cut_thin_arms on. 438 runs for the main sweep (stickiness 0 to 1 in 8 values, strength 0.05 to 1, coast_weight 0 to 1000, target amplitude 0 to 0.3), plus runs at neighboring values.
closed: 2026-12-09 02:20
---

## Question

The effect of `stickiness` does not look predictable: some borders shrink to nothing and others do not, and with the thin-arm cut on Brazil keeps a thin arm around Paraguay. Is the effect of stickiness, and of the other main parameters, predictable?

## Mechanism

Energy: (1 - strength) times the position pull to the anchors, plus strength times the shared-border and coast tension, plus `coast_weight` times the coast pull, minimized under one area constraint per polygon part. A coast edge has tension weight 1; a shared edge has `border_cost(stickiness) / 2` in each of its two rings, so a shared border counts `border_cost` times a stretch of coast (5 - 4 * stickiness, previously 2 - stickiness). Tension is divided by the circumference of disks with the target areas.

Per round (up to 40): a descent (at most 600 iterations); then either the release of short borders or, if none is pending and `cut_thin_arms` is on, the thin-arm step; then a new mesh.
- Release rule: a border is released when it is shorter than 0.05 times the square root of the smaller target area and shorter than half of its length at the start of the round. This does not depend on `stickiness` or `strength`.
- Thin-arm test: chord to arc-length ratio below 0.7 at a length of 0.5 times the square root of the target area. It sees only the current shape and does not depend on stickiness, strength or coast weight. A region may be retracted at most 12 units per run; a failed attempt costs 4. A retraction needs a neighbor to receive the land.
- Protected: coast borders, borders with a non-plain junction, borders whose release opens enclosed water or removes the last land link (unless `allow_split`), and borders that would undo an earlier exchange.
- Discrete and order dependent: which tips exist in which round, skipping of overlapping operations within a round, the retraction budget, and the history and protection sets. Each such event reshapes the later rounds.

## Result

Identical re-runs give byte-identical geometry. Area error is at most 1e-7, there are no holes, and overlap is 0 (Europe's 5e-9 is in the input) in all runs. Run time is 1 to 15 s per run.

**Predictability, stickiness sweep** (new mapping unless noted; rho is the Spearman correlation of total border length with the parameter, mono5 the share of start pairs with a monotone border length allowing 5 % slack, flips the pair-set differences against a neighbor run at stickiness + 0.02, IoU the mean per-region overlap with that neighbor):

| sweep | South America rho / mono5 / flips / IoU | US states rho / mono5 / flips / IoU | Europe rho / mono5 / flips / IoU |
|---|---|---|---|
| stickiness, cut on | -0.93 / 0.52 / 12 / 0.92 (worst region 0.49) | -1.00 / 0.86 / 0 / 0.98 | -1.00 / 0.77 / 0 / 0.98 |
| stickiness, cut off | -1.00 / 0.78 / 0 / 0.99 | -1.00 / 0.79 / 0 / 0.98 | -1.00 / 0.79 / 0 / 0.99 |
| stickiness, old mapping, cut on | -0.57 / 0.48 / 7 / 0.92 | -1.00 / 0.93 / 0 | -1.00 / 0.97 / 0 |
| strength, cut on | -0.40 / 0.22 / 17 / 0.86 | -0.98 / 0.66 / 4 | -0.98 / 0.56 / 0 |
| coast_weight, cut on | +0.14 / 0.35 / 15 / 0.93 | -1.00 / 0.71 / 0 / 0.99 | -0.32 / 0.69 / 0 / 0.99 |
| target amplitude, cut on | 0.00 / 0.35 / 15 / 0.93 | -0.57 / 0.81 / 1 | -0.25 / 0.25 / 0 |

Per-pair monotonicity without slack is low (0.2 to 0.6) even when the total border length is monotone: junctions slide, so single borders jitter while the total falls.

**Stickiness, new mapping, borders / coast (km) at stickiness 1 and 0:**

| map | run | borders / coast | compactness | displacement | pairs lost / gained |
|---|---|---|---|---|---|
| South America | 1, cut on | 20,736 / 25,241 | 0.71 | 0.15 | 5 / 3 |
| South America | 0, cut on | 12,475 / 40,329 | 0.72 | 0.18 | 7 / 3 |
| South America | 1, cut off | 25,522 / 25,141 | 0.66 | 0.04 | 0 / 0 |
| South America | 0, cut off | 19,888 / 34,012 | 0.67 | 0.12 | 1 / 0 |
| US states | 1 | 28,995 / 23,950 | 0.65 | 0.07 | 0 / 0 |
| US states | 0 | 24,381 / 31,830 | 0.67 | 0.16 | 1 (Ohio-Michigan) / 0 |
| Europe | 1 | 15,641 / 28,802 | 0.72 | 0.07 | 0 / 0 |
| Europe | 0 | 11,419 / 36,156 | 0.73 | 0.16 | 1 (France-Italy) / 0 |

The new mapping changes total borders by 16 to 27 % on the US, Europe and South America with the cut off (the old mapping 3 to 6 %).

![Stickiness sweep, new and old mapping, cut on and off](stickiness.png)

figure: Equal-area South America, stickiness from 1 to 0, new and old border cost, thin-arm cut on and off.

![Per-pair border length against stickiness](stickiness_pairs.png)

figure: Border length of each start pair against stickiness, four panels; Brazil-Paraguay in red, pairs that appear in green.

**Which borders vanish.** Not the shortest ones. On South America the short-border rule releases only Chile-Peru (179 km at the start, rank 1 by length over the square root of the smaller area), at every stickiness below 0.9. Brazil's western links (Colombia, Venezuela, Peru) and Chile-Bolivia are released by the thin-arm step, at borders of 280 to 300 km, 4.8 to 5.3 times the release length. Ohio-Michigan (rank 8 of 107) and France-Italy (rank 15 of 71) go only at stickiness 0. They are small regions with narrow or lake-side borders, or the base of an arm; initial length over the square root of the area predicts the order only roughly.

**The Brazil-Paraguay arm.** With the cut on at stickiness 1, Brazil spends its retraction budget: its counter reaches 12 in round 6, after four failed attempts at the arm tips (4 each), so from round 7 no further retraction of Brazil is allowed and the arm stays. At stickiness 0.9, 0.75 and 0.6 the counter ends at 6, 5 and 10, the budget lasts, and the arm is shorter or gone; at 0.3 the counter reaches 15, the budget is spent again and the arm returns. With the cut off the arm is held by the coast pull and the area constraint, and no border of the arm becomes shorter than the release length. With the budget raised to 60 the arm shrinks at stickiness 1 but does not disappear. Brazil-Paraguay border length with the cut on is non-monotone (1952, 1534, 868, 829, 996, 1944, 1179, 1079 km from stickiness 1 to 0).

![Zoom on the Brazil-Paraguay arm](brazil_paraguay_zoom.png)

figure: The thin strip of Brazil along the east coast near Paraguay; each title gives the thin fraction.

**Other parameters** (figures `strength.png`, `coast_weight.png`, `target_areas.png`, `allow_split.png`, `cut_thin_arms.png`):
- `coast_weight`: the most predictable. Coast length is monotone on all three maps (South America 23.9 to 32.4 thousand km from 0 to 1000); compactness falls monotonically on the US and Europe. Topology on South America with the cut on flips 0 to 5 pairs.
- `strength`: borders are monotone on the US and Europe and on South America with the cut off. Europe is nearly unchanged at 0.1 or less (compactness 0.49) and jumps to 0.70 at 0.2; on the US, 4 pairs are cut and 4 gained by the thin-arm test at 0.1 or less.
- `cut_thin_arms`: predictable as a switch, not in its effect: it is the main source of chaos on South America and changes almost nothing on the US and Europe.
- `allow_split`: no effect in 18 comparisons (3 maps, stickiness 1, 0.5, 0); the last land link never gets short enough.
- `target_areas`: not monotone; South America is chaotic, Europe at amplitude 0.3 is not compacted (compactness 0.48, the input value), the US at 0.3 takes 15 s.

## What this shows

- Stickiness smoothly controls how much shared borders shorten and the coast lengthens (rho -0.93 to -1.00 in 10 of 12 cases, no flips at a step of 0.02 apart from South America with the cut on). It does not control which links are released: 0 to 1 pairs part on the US, Europe and South America with the cut off.
- South America with the cut on is not predictable: a step of 0.02 flips up to 12 pairs and the worst region overlaps its neighbor run at 0.49. The cause is the thin-arm step (a budgeted, order-dependent surgery that does not see stickiness), not the border cost.
- The widened range gives a clear effect on border and coast lengths without new defects on these maps.

## Prototype (local patch, library unchanged)

Scale the release length with the border cost, so that lower stickiness releases borders that are short for their cost: release length 0.05 times A: the cost, B: the square root of the cost, C: 1 + 0.5 (cost - 1); R: only the retraction budget raised from 12 to 60. Pairs lost from stickiness 1 to 0 (8 values); flips and IoU as above; compactness, area error (at most 8e-8) and holes are unchanged by all variants:

| variant | South America, cut on | South America, cut off | US, cut on | Europe, cut on |
|---|---|---|---|---|
| base | 5,6,6,7,7,6,7,7; 12 flips; 0.92 | 0,1,1,1,1,1,1,1; 0; 0.99 | 0 x7, 1; 0; 0.98 | 0 x7, 1; 0; 0.98 |
| A | 5,6,7,6,5,6,8,9; 14; 0.93 | 0,1,1,2,4,3,4,5; 5; 0.95 | 0,0,0,0,1,1,2,2; 5; 0.98 | 0,0,0,0,0,2,3,3; 2; 0.97 |
| B | 5,5,6,6,6,7,7,8; 13; 0.91 | 0,1,1,1,1,1,2,5; 3; 0.96 | 0,0,0,0,0,0,2,1; 0; 0.99 | 0,0,0,0,0,1,1,2; 0; 0.98 |
| C | 5,6,6,6,6,5,5,7; 20; 0.89 | 0,1,1,1,1,2,4,5; 9; 0.95 | 0,0,0,0,0,1,2,1; 2; 0.98 | 0,0,0,0,0,1,2,2; 6; 0.96 |
| R | 5,6,6,7,7,7,7,7; 10; 0.92 | as base | as base | as base |

- A, B and C make release progressive on the US and Europe (0 pairs lost at stickiness 1, 2 to 3 at 0) and on South America with the cut off (0 to 5), at the price of more flips on South America (3 to 9). B is the best compromise: no flips on the US and Europe, 3 on South America with the cut off; border totals stay monotone (rho -0.98 or lower, A on South America with the cut off -0.83).
- R removes the non-monotone dip in total borders on South America at stickiness 0.3 (14,118 against 16,214 km) but not the pair chaos (10 flips).
- None fixes South America with the cut on: the chaos comes from the arm surgery. That would need the thin-arm test to see stickiness or border cost, or a single deterministic pass, or an explicit release parameter.

## Limits

Three maps, single runs per setting except the neighbor runs. Scripts and raw tables are in `data/`; the library was not changed. The Hausdorff distance of the stickiness runs on South America with the cut on exceeds 0.3 region sizes; it is below 0.05 for the other runs.
