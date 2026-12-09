---
title: "compact_coverage redesign: continuous release instead of discrete topology steps"
description: Why compact_coverage does not behave like a soap bubble (discrete release and thin-arm steps, frozen zero-width arms, a stability limit of the border cost), nine alternatives prototyped and measured on four maps, and a recommended design (continuous release with continuation, release parameter, border cost 2 - stickiness).
kind: exploration
topic: flow
project: carto-flow
status: led-to
related: compaction-parameter-study, compact-how-to-pr, compaction-zc2-pr
date: 2026-12-08 04:30
before: origin/docs/compact-how-to-sweep at 59e4236 (current algorithm)
after: scratch prototypes only (data/zengine.py, zengine2.py, zengine_one.py, zstrict.py, mbo.py); the library is unchanged
inputs: equal-area South America (13 regions, 23 start pairs), US states (49), Europe without Russia (38), Africa (stickiness and strength sweeps). About 2,400 runs. Single runs per setting plus neighboring-value runs.
closed: 2026-12-09 02:20
---

## Question

Every parameter of `compact_coverage` should have a predictable, smoothly changing effect. Why does the current algorithm not give a soap-bubble-like evolution (Brazil at high strength), and which design fixes it?

## Diagnosis

**Continuous.** On a fixed mesh the descent minimizes a smooth energy under smooth area constraints, so the result changes continuously with the parameters except where two local minima swap. Total border and coast lengths are smooth (rank correlation of total border length between -0.86 and -1.00 on the US and Europe for every method).

**Discrete in the current algorithm:**
- Release timing: a border is released at the first iteration where its length crosses the threshold, mid-descent, and also depends on round history (the half-of-start-length rule).
- Thin-arm step: the chord to arc-length test sees no parameter; each cut jumps the geometry by up to the arm width (0.1 to 0.3 times the square root of the area).
- Budgets and history: 12 retraction units per region, a failed attempt costs 4, undo refusal, protection after a failed exchange, a 120-iteration cap after a retraction.
- Batch skipping: operations in a round that touch each other are skipped in plan order.

A small difference in the state changes which events happen and in what order, and every event reshapes all later rounds.

**Why Brazil is not a soap bubble.** In a foam the tip of a thin arm is pulled back by a net force, so the arm retracts continuously. On the mesh, the area-preserving descent thins an arm faster than it retracts; the two walls meet, and the safety rules freeze it (vertices closer than 0.01 spacings to another feature are pinned; no pair of features may close by 0.9 of their distance). At strength 1, coast weight 0, thin-arm cut off: 98 of 1,242 vertices are pinned along two zero-width arms of Brazil; in the last 1,038 iterations every trial step raised the energy; interior junctions are 15 degrees off 120; a descent of 20,000 iterations with tolerance 1e-6 ends in the same state. The chord-based thin-arm step exists to undo this artifact with a large cut that ignores the parameters; Brazil's leftover arm around Paraguay is the same artifact.

![Brazil's frozen zero-width arms](t_stuck.png)

figure: Zero-width arms of Brazil frozen by the safety rules in the current algorithm.

**Stability limit of the border cost.** At a junction of two regions and water, Young's law gives a water angle of 2 arccos(cost / 2); for cost 2 or more there is no equilibrium. With cost 5 - 4 * stickiness that is stickiness 0.75 or lower, so the widened range spans two physical regimes. Evidence: in the prototype Z, pair flips on South America occur only at cost 2.8 or more (flips 0, 0, 1, 0, 6, 4, 8, 3 from stickiness 1 to 0), and the raster method M fills coastal borders with one-pixel water films at stickiness 0 (75 holes).

**The low-strength threshold is partly the stop rule.** The descent stops when 95 % of vertices moved less than 0.1 spacings over 30 steps, which stops it near the input at strength 0.1 or less. Europe at strength 0.05, 0.1, 0.2: compactness 0.493, 0.495, 0.701 with the current stop rule, 0.512, 0.548, 0.713 with strict criteria.

**Invariants.** Hard per-part areas mean an arm's land must go to a neighbor, so a peninsula with water on both sides cannot retract. Shared vertices mean a border disappears only by a T1 exchange, never by thinning. Forbidden releases need barriers, which are themselves discontinuities. The no-crossing rule freezes collapsed arms. A region under 1 % of the mean area (the District of Columbia) is below the mesh resolution and jumps between neighbor runs in every method.

**What each parameter should do in an ideal design:**
- `strength`: how far shapes move toward the bubble equilibrium; compactness and the set of cut links only grow with it.
- `coast_weight`: how closely the outline follows the input; the coast deviation falls monotonically as it rises.
- `stickiness`: the cost of a shared border relative to coast, within the stable regime; total border length falls monotonically as it falls.
- `release` (new): the length or width, relative to the square root of the area, below which a link is cut; a larger value cuts a superset of links and changes nothing else.
- `allow_split`: whether the last land link between two regions may be cut by the same rule.
- `target_areas`: the areas held; the result follows them continuously.

## Candidates

- Z: continuous release. No chord test, no budgets. A new parameter `release` r sets the length l_r = r times the square root of the smaller area; releasable borders get a barrier below l_r (floor l_r / 2) instead of ending the descent; a border is released if its converged length is below 1.1 l_r; an arm is zipped if its two walls are closer than (r / 2) times the square root of the area, removing only the collapsed stretch; changes apply in deterministic order and arcs are resampled after each.
- Z1: Z with a single topology pass. ZB: Z with the release length scaled by the square root of the cost (the foam-style T1 threshold). ZS: Z with a converged descent. ZC: Z with continuation in 5 steps from the input to the requested parameters. Z2: Z with border cost 2 - stickiness (stays in the stable regime). ZO2: Z2 with one change per round. ZC2: ZC with cost 2 - stickiness.
- M: implicit raster threshold dynamics with volume constraints (topology needs no rules); run on South America only.

## Results

Cells read: rank correlation of total border length / share of start pairs whose border length never rises by more than 5 % (mono5) / pairs that vanish and come back / pair flips against the neighbor run (mean, max) / worst per-region overlap with the neighbor run / median border length in square roots of the area at the last value before it vanishes (small means links thin out before they go). Equal-area South America:

| method | stickiness | strength | coast_weight | release |
|---|---|---|---|---|
| current | -0.93 / .52 / 2 / 1.5, 5 / .49 / .21 | -0.40 / .13 / 7 / 1.0, 5 / .47 / .24 | +0.14 / .22 / 4 / 1.7, 5 / .48 / .38 | |
| Z | -0.83 / .22 / 6 / 2.8, 8 / .54 / .31 | -0.93 / .43 / 1 / 1.0, 4 / .44 / .15 | -0.68 / .22 / 1 / 1.1, 3 / .78 / .34 | -0.20 / .17 / 2 / 0.8, 2 / .82 / .29 |
| Z1 | -1.00 / .43 / 0 / 0.1, 1 / .82 / .05 | -1.00 / .43 / 0 / 0, 0 / .62 / .05 | -1.00 / .48 / 0 / 0, 0 / .92 | -0.08 / .30 / 0 / 0, 0 / .93 / .05 |
| ZS | -0.79 / .22 / 8 / 4.0, 11 / .56 / .22 | -0.93 / .43 / 1 / 1.5, 8 / .42 / .12 | -0.25 / .30 / 2 / 0.6, 2 / .73 / .77 | -0.74 / .35 / 3 / 0.8, 4 / .75 / .27 |
| ZC | -0.74 / .30 / 4 / 2.2, 10 / .46 / .07 | -0.98 / .43 / 1 / 0.5, 3 / .29 / .07 | -0.79 / .26 / 2 / 0.6, 2 / .87 / .11 | -0.55 / .35 / 1 / 0, 0 / .93 / .26 |
| Z2 | -0.71 / .57 / 0 / 0.9, 3 / .78 / .37 | as Z | as Z | as Z |
| ZO2 | -0.67 / .52 / 1 / 0.4, 2 / .74 / .15 | -0.67 / .09 / 2 / 0.6, 3 / .53 / .26 | -0.61 / .17 / 2 / 1.1, 3 / .62 / .33 | -0.59 / .35 / 0 / 1.5, 9 / .56 / .23 |
| ZC2 | -0.64 / .52 / 1 / 1.0, 3 / .81 / .37 | -0.98 / .43 / 1 / 0.5, 3 / .29 / .07 | -0.79 / .26 / 2 / 0.6, 2 / .87 / .11 | -0.55 / .35 / 1 / 0, 0 / .93 / .26 |
| M | -1.00 / .78 / 0 / 0.1, 1 / .81 / .43 | -0.98 / .61 / 0 / 0, 0 / .95 / .23 | -0.64 / .70 / 1 / 0, 0 / .91 / .36 | |

The strength, coast weight and release sweeps run at stickiness 1, where Z2 equals Z and ZC2 equals ZC. ZB equals Z there; on the stickiness sweep it scores -0.98 / .39 / 1 / 2.4, 9 / .59 / .14.

Pairs lost along the strength sweep on South America (0.05 to 1): current 3, 3, 2, 5, 7, 6, 3, 2 (not monotone); Z 1, 1, 2, 2, 1, 2, 2, 3 (not monotone); ZC2 1, 1, 1, 2, 3, 3, 4, 4 (monotone); M 2, 3, 6, 6, 7, 7, 7, 7 (monotone).

**US, Europe, Africa.** Flips are 0 or nearly 0 for every method, with these exceptions: the current algorithm on US strength (mean 0.2, max 2, thin-arm cuts at strength 0.1 or less); ZC and ZC2 on US strength (mean 0.2, max 2); Z and Z2 release on the US (12 flips at release 0.2 against 4 for ZC2); ZB on Europe stickiness (up to 11). Stickiness mono5 for current / Z2 / ZC2: US 0.83 / 0.85 / 0.99, Europe 0.72 / 0.80 / 0.96, Africa 0.85 / - / 0.99 (0 flips, 0 returns). Africa strength sweep: 0.56 for current against 0.87 for ZC2.

**Soap-bubble check** (equal-area South America, strength 1, stickiness 1; compactness / mean deviation from 120 degrees / pairs lost):

| method | coast_weight 30 | coast_weight 3 | coast_weight 0 |
|---|---|---|---|
| current | .72 / 13.8 / 2 | .76 / 9.6 / 3 | .78 / 5.2 / 4 |
| Z | .76 / 2.6 / 3 | .79 / 2.0 / 2 | .85 / 0.7 / 4 |
| ZC2 | .77 / 2.1 / 4 | .78 / 8.7 / 2 | .84 / 2.0 / 2 |
| M | .61 / 11.7 / 7 | .64 / 13.0 / 7 | .64 / 11.7 / 8 |

![Soap-bubble check: input, current, ZC2, Z and M at strength 1](soap_bubble.png)

figure: Equal-area South America at strength 1 and stickiness 1, coast weight 30, 3 and 0. The current algorithm leaves Brazil a band along the east coast; Z and ZC2 round it into a cell, and at coast weight 0 the map becomes a bubble cluster with junctions within 1 to 2 degrees of 120 and circular-arc borders (circle-fit residual under 1e-4 of the border length).

![Current against ZC2, stickiness sweep](sweep_cur_stickiness.png)

figure: Stickiness sweep, current algorithm.

![ZC2 stickiness sweep](sweep_ZC2_stickiness.png)

figure: Stickiness sweep, ZC2 (cost 2 - stickiness).

![Current against ZC2, per-pair border length against strength](pairs_strength_cur_ZC2.png)

figure: Border length of each start pair against strength, current algorithm and ZC2.

![Per-pair border length against stickiness](pairs_stickiness_cur_ZC2.png)

figure: Border length of each start pair against stickiness, current algorithm and ZC2.

Links thin before they vanish: median border length before vanishing 0.07 for ZC2 against 0.24 for the current algorithm. Continuation path dependence (ZC2 with 3 or 10 steps against 5): Europe 0 flips; South America at default 0 to 1; South America at strength 1 up to 5 flips, worst overlap 0.45 to 0.58. No method carries state between calls.

**Defects and run time.** All methods are deterministic (byte-identical repeats) with valid geometry. Current: area error at most 1e-7, no overlap, no holes. Z family: area error at most 2e-3 (3 % in one ZS run on the US), overlap at most 6e-5, tiny enclosed water (at most 0.2 % of a mean region) in up to 47 of 66 US runs, from zips and exchanges at the coast. M: area error 0.2 %, no overlap. Median run time (South America / US / Europe / Africa, seconds): current 4 / 9 / 9 / 23; Z 3 / 8 / 4; Z2 5 / 17 / 11; ZC2 10 / 28 / 21 / 5; ZS 23 / 38 / 57 (4 runs over 5 minutes, all at stickiness 0.32 or lower); M 116 (South America).

**Why M is not the answer.** It has the steadiest topology, but Chile and the small islands are cut at every setting (features thinner than the smoothing kernel vanish), islands merge with the mainland at low coast weight, junctions are 10 to 15 degrees off 120, smaller kernels freeze the interfaces, and it is 15 to 40 times slower.

## Recommendation: ZC2

Continuous release with continuation and a bounded border cost: the only candidate that fixes the soap-bubble case and improves predictability on all four maps. Z2 is the cheaper fallback with the same soap-bubble result but somewhat worse behavior in strength on South America (flips 1.0, max 4 against 0.5, max 3, and a non-monotone cut sequence).

Algorithm:
1. Build the mesh as now.
2. For t = 0.2, 0.4, ..., 1 use strength t * s and cost 1 + t (c - 1), and repeat until nothing is pending: descend to convergence with a barrier below l_r on releasable borders and no early stop; from the converged state release borders shorter than 1.1 l_r (T1 exchange, new border 1.5 l_r); zip collapsed arms whose walls are closer than l_r / 2; apply in order of length over threshold, skipping changes that touch each other, and resample the changed arcs.
3. Place islands and check areas as now.

| parameter | range | default | effect |
|---|---|---|---|
| `strength` | (0, 1] | 0.3 | how far shapes move toward the bubble equilibrium |
| `coast_weight` | at least 0 | 30 | pull of the coast to the input outline |
| `stickiness` | [0, 1] | 1 | border cost 2 - stickiness; cap the cost at about 1.8 |
| `release` (new) | 0.01 to 0.2 | 0.05 | length and width thresholds relative to the square root of the area |
| `allow_split`, `target_areas` | | | as now |

The cap at about 1.8: cost 2 is the stability limit itself; at stickiness 0 the ZC2 border total is non-monotone (21.5 thousand km against 20.0 at 0.15) and Brazil-Paraguay jumps.

API: add `release`; remove `cut_thin_arms` (collapsed arms are cut by `release`); redefine `stickiness` as cost 2 - stickiness, so regions no longer separate along the coast at low stickiness (above cost 2 that is a physical instability and cannot be smooth; the look would need its own explicit rule). Keep: mesh, energy kernels, solver, `exchange`, `rings_valid`, islands, the undo guard, protection after a failed exchange. Remove: the `find_tips` chord test, retraction budgets, the 120-iteration cap after a retraction, the solver's early return on a short border, the half-of-start-length rule. Add: the barrier on releasable borders, a wall-distance thin-arm test, zip with water on both sides allowed, arc resampling, the continuation loop.

Effort: about 3 to 5 days, around 300 changed lines mostly from `zengine.py` and `zengine2.py`, plus tests, docs, regenerated examples and a visual check page.

Risks: run time 2 to 3 times the current on the US and Europe (Africa faster, 5 s against 23 s); tiny enclosed water and slivers after zips at the coast (needs an enclosed-water check after each zip and cleanup of small parts); area error up to 2e-3 after zips (needs another area pass); on large rearrangements (equal-area South America at strength 0.8 or more) the result still depends on the number of continuation steps, since topology there behaves like a metastable foam and no local method tested is path independent; strength 0.1 or less still stops near the input until the stop rule is replaced by a gradient criterion (ZS shows the benefit at 3 to 6 times the run time).

## Open questions

1. Is losing "regions part along the coast at low stickiness" acceptable, given that above cost 2 it is an unstable regime that cannot be made smooth, or should that look come from a separate explicit option?
2. Is 2 to 3 times the run time acceptable for continuation (otherwise Z2)?
3. Should `release` cut thin arms that already exist in the input before tension has thinned them? Currently only collapsed arms are cut, so gentle settings keep input panhandles.

## Limits

Four maps; one untuned prototype per idea (release slack 1.1, new border 1.5 l_r, zip width l_r / 2, walk cap 0.25 times the square root of the area, 5 continuation steps); M on South America at one resolution; `target_areas` and `allow_split` not swept again; Africa only stickiness and strength sweeps for current and ZC2. Scripts and tables are in `data/`.
