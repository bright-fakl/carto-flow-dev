---
title: "Compaction follow-up study"
description: Follow-up measurements on the compaction redesign. M with separate components and speed-ups (fast on South America only, slow and lossy elsewhere); the effect of stickiness in ZC2 at other settings (clear and mostly monotone in border length at high strength, small at the default); why Brazil is buried at strength 1 and coast weight 0, with two exposure options (a coast floor works, a coast discount does not); the run time of ZC2 (the earlier numbers were inflated by parallel load; no tested speed-up leaves the result unchanged).
kind: exploration
topic: flow
project: carto-flow
status: led-to
related: compaction-redesign-study, compaction-parameter-study, compaction-zc2-pr, compaction-coast-floor-pr
date: 2026-12-08 16:00
before: ZC2 and M of the redesign study (zengine2.py with border cost 2 - stickiness, mbo.py), library vendored at 59e4236
after: scratch prototypes only (data/m2.py, data/zc2.py); the library is unchanged
inputs: equal-area South America (13 regions), US states (49), Europe without Russia (38), Africa (51). About 600 runs. Timings are single runs in one process unless stated.
closed: 2026-12-09 02:20
---

## Questions

1. M: keep islands and small fragments apart from the mainland; make M fast enough to compare on all maps.
2. ZC2: does stickiness have a meaningful, predictable effect at settings other than the default?
3. ZC2: why is Brazil buried at strength 1 and coast weight 0, and can an option keep coastal regions on the coast smoothly?
4. ZC2: how much of the run time can be removed without changing the result?

## Corrections to the redesign study

- **M does not cut Chile at every setting.** In the 23 sweep runs of M on South America, mainland Chile is split in 7 (strength 0.1 to 0.3 at coast weight 30; coast weight 30 to 1,000 at strength 0.3) and whole in the other 16, including all runs at strength 0.45 or more and all stickiness values below 1. The Tierra del Fuego fragments (Argentina 1.3 %, Chile 7.4 % of the region) vanish in almost every run; they survive only at coast weight 300 and 1,000. The Falklands touch the mainland in 6 of 23 runs (coast weight 0, 3, 100, 300, 1,000 and strength 0.05).
- **The run times were measured under load.** The redesign study timed runs inside a pool of 6 processes. Alone, with 2 numba threads, ZC2 at the default takes 2.0 s on South America, 4.8 s on the US, 4.4 s on Europe and 1.8 s on Africa (byte-identical results), against reported medians of 10, 28, 21 and 5 s. M at the default takes 27 s alone (49 s at strength 1, coast weight 0), against the reported median of 116 s.

## 1. M

### Separate components (1a)

Option `components` in `m2.py`: every input part is its own phase with its own pixel count (its share of the region's target). Parts linked by shared borders form a component; each component may only occupy its own domain (pixels nearer to it than to any other component in the input), minus a one-pixel moat. Contact with another component costs two coasts, so a component gains nothing by moving next to another one. Parts that are islands by the rule of the mesh (alone in their component, not the largest part of the region, under 1 % of the region) are not phases and are added back unchanged.

Equal-area South America (gap: distance from the Falklands to other land in square roots of the mean area):

| setting | without components | with components |
|---|---|---|
| strength 0.3, cw 30 | gap 0.17; fragments gone; Chile split | gap 0.14; both fragments kept; Chile split |
| strength 1, cw 30 | gap 0.20; fragments gone | gap 0.12; fragments kept; Chile split |
| strength 1, cw 3 | Falklands attached (gap 0); fragments gone | gap 0.09; fragments kept |
| strength 1, cw 0 | Falklands attached; fragments gone | gap 0.09; fragments kept |

Fragment shares are within 0.001 of the input in all 8 runs with components. Compactness drops by 0.01 to 0.03 (fragments and Falklands no longer merge into round blobs). Components do not stop M from cutting mainland Chile where it already did (a feature thinner than the smoothing width). A first version that counted other components as water drew the Falklands to the moat at coast weight 0 (one interface replaces two); tension 2 between components fixes this.

![M with separate components](m_islands.png)

figure: M on equal-area South America at four settings: previous scheme, with separate components, fast scheme with separate components.

### Speed (1b)

Profile of the baseline (strength 0.3, coast weight 30, 27 s): the multiplier loop of `assign` 75 % (np.partition 10.4 s, argmin 3.4 s, about 8.5 sweeps per iteration), FFT 20 %. Each change adds to the one before; times in seconds for (strength 0.3, cw 30) / (1, 30) / (1, 3) / (1, 0); IoU is the mean per-region overlap with the baseline result (minimum in brackets where it matters).

| step | time | IoU with baseline |
|---|---|---|
| baseline | 26.8 / 39.1 / 25.1 / 49.4 | |
| float32 FFT (scipy) | 24.4 / 35.1 / 21.4 / 43.0 | 1.00 / 1.00 / .997 / .987 (min .97) |
| water indicator as 1 minus the sum | 22.2 / 30.2 / 18.2 / 33.5 | same |
| band near interfaces, candidate phases, compiled two-smallest loop | 15.7 / 22.5 / 14.1 / 24.6 | .998 / .999 / .997 / .987 (min .97) |
| coarse-to-fine, width 4 pixels per grid | 2.1 / 1.9 / 1.5 / 1.6 | .95 / .65 / .82 / .56 (min .81 / .31 / .57 / .17) |
| label-change stop at 1e-3 | 1.7 / 1.4 / 1.3 / 1.4 | about as the previous row |
| 4 FFT threads | 1.5 / 1.3 / 1.1 / 1.1 | same |
| instead: coarse-to-fine, width 8 pixels | 4.6 / 4.8 / 7.7 / 6.8 | .99 / .84 / .97 / .81 (min .95 / .37 / .95 / .58) |

The steps up to the band are nearly exact (1.6 to 2 times faster). Coarse-to-fine gives the large speed-up (13 to 30 times) but a different result at strength 1: the baseline's own neighbor run (strength x 0.98) overlaps .994 / .991 / .985 / .930 (min .98 / .98 / .98 / .90), so the coarse result is further from the baseline than M is from itself, and the coarse scheme is less stable against the same neighbor run (.99 / .91 / - / .86, min .98 / .62 / - / .50). Quality numbers stay close to the baseline (compactness .539 / .572 / .643 / .654 against .542 / .610 / .642 / .638; lost pairs 6 / 8 / 7 / 7 against 6 / 7 / 7 / 8; mean deviation from 120 degrees 10 to 13 for both). The 8-pixel width at (1, 3) ran next to another job. Not tried: separable Gaussians (the FFT is no longer the hot spot).

![M speed-ups](m_speed.png)

figure: M on equal-area South America: baseline, its neighbor run, band, coarse-to-fine with 8 and 4 pixel widths.

### Other maps

The fast scheme (coarse-to-fine, band, components) reaches the 20 s goal on South America only. Run time grows with the pixel count (bounding box over mean region area: 0.2 million on South America, 0.5 on the US, 0.6 on Africa, 1.9 on Europe) times the number of phases: alone, one default run takes 85 s on the US, 55 s on Africa, 79 s on Europe; in the small sweep (US and Africa 3 runs in parallel, Europe alone) 110 to 200 s, 53 to 100 s and 52 to 102 s. Small sweep: strength 0.3, its neighbor, strength 1 at coast weight 30, 3 and 0; ZC2 at the same settings in brackets.

- US: the District of Columbia (0.1 % of the mean area, 5 pixels) vanishes in every run (area error 1.0); lost pairs 10 to 19 (ZC2 0 to 1); deviation from 120 degrees 12 to 13 (ZC2 4 to 11).
- Africa: compactness 0.55 to 0.64 (ZC2 0.71 to 0.83); lost pairs 6 to 17 (ZC2 2 to 3); area error up to 1.3 % (ZC2 below 1e-7); neighbor overlap .98 / min .89.
- Europe: compactness 0.50 to 0.59 (ZC2 0.72 to 0.79); lost pairs 3 to 12 (ZC2 0); area error up to 2.6 %; deviation from 120 degrees 11 to 16 (ZC2 5 to 6); neighbor overlap .99 / min .94.

![Fast M against ZC2 on Africa](m_maps_af.png)

figure: Africa: fast M at strength 0.3, strength 1 (cw 30) and strength 1 (cw 0), and ZC2 at strength 1 with cw 30 and 0. Same layout for the US (m_maps_us.png) and Europe (m_maps_eu.png).

**Conclusion on M.** Components solve the island and fragment problem. Speed is reached on South America only by coarse-to-fine, which changes the result and lowers the neighbor stability at strength 1; on the other maps M stays 10 to 30 times slower than ZC2, loses a region below the grid, cuts more links and is less compact. M is not a candidate for the library.

## 2. ZC2 stickiness

Stickiness sweeps (0, 0.15, ..., 1; border cost 2 - stickiness) at five more settings on four maps, plus the default sweep of the redesign study. Cells: change of total border length from stickiness 1 to 0 / rank correlation of border length with stickiness / smallest per-region overlap between stickiness 0 and 1 / pair flips summed over neighboring stickiness values.

| setting | South America | US | Europe | Africa |
|---|---|---|---|---|
| strength 0.3, cw 30 (default) | -3 % / .64 / .78 / 4 | -3 % / 1.00 / .84 / 0 | -6 % / 1.00 / .68 / 0 | -3 % / 1.00 / .54 / 0 |
| strength 0.4, cw 30 | -8 % / .55 / .76 / 12 | -3 % / .98 / .84 / 0 | -7 % / 1.00 / .59 / 0 | -3 % / .98 / .47 / 0 |
| strength 0.8, cw 30 | -15 % / .98 / .50 / 1 | -4 % / 1.00 / .65 / 0 | -10 % / .93 / .64 / 0 | -3 % / 1.00 / .26 / 0 |
| strength 1, cw 30 | -20 % / .98 / .23 / 5 | -6 % / 1.00 / .58 / 0 | -12 % / .98 / .23 / 0 | -4 % / 1.00 / .28 / 0 |
| strength 1, cw 3 | -17 % / .81 / .17 / 26 | -11 % / 1.00 / .34 / 0 | -9 % / .86 / .35 / 10 | -5 % / .93 / .35 / 0 |
| strength 1, cw 0 | -30 % / .90 / .02 / 19 | -17 % / 1.00 / .12 / 2 | -18 % / .98 / .03 / 2 | -6 % / .83 / .38 / 4 |

Coast length rises by about as much as borders fall (South America +4 % at the default, +44 % at strength 1, cw 0; US +2 % and +37 %). The water angle at coast junctions moves toward the Young angle 2 arccos((2 - k) / 2) (120, 78 and 0 degrees at stickiness 1, 0.45, 0) but stays above it because of the coast pull and the position term: median 128 / 101 / 38 degrees on South America at strength 1, cw 0; 124 / 88 / 47 on the US; 130 / 107 / 89 on South America at the default.

Findings:

- The effect scales with strength, as it must: stickiness weights only the tension, whose share of the energy is the strength. At the default it changes border length by 3 to 6 % (the "very subtle" look); at strength 1 by 4 to 30 %, clearly visible (regions become separate bubbles touching along short borders).
- It is predictable in border length (rank correlation 0.93 to 1.00 in 18 of 24 cells, 0.55 to 0.90 in the others) and in topology on the US, Europe and Africa (0 flips in 14 of 18 cells, at most 10). South America is the exception: at strength 1 and low coast weight it flips 19 to 26 pairs along the sweep, the same metastable rearrangements the redesign study found for strength.
- Africa reacts least (-3 to -6 %).

![Stickiness at strength 1, coast weight 0](stick_s1c0.png)

figure: ZC2 stickiness sweep at strength 1, coast weight 0, on South America, the US and Europe (stickiness 0, 0.3, 0.6, 0.9, 1).

![Stickiness at strength 1, coast weight 30](stick_s1c30.png)

figure: The same at coast weight 30.

**Recommendation: keep stickiness as border cost 2 - stickiness** and document that its effect grows with strength. A redefinition that makes it stronger at the default would need cost above 2, the unstable regime. Dropping it loses little at the default but removes the only control of how far regions part along the coast at high strength.

## 3. Brazil at strength 1 and coast weight 0

**Why Brazil.** Snapshots after each continuation step (strength t, cw 0):

| t | 0.2 | 0.4 | 0.6 | 0.8 | 1.0 |
|---|---|---|---|---|---|
| Brazil coast share | .28 | .21 | .19 | .16 | .02 |
| Brazil neighbors | 8 | 7 | 7 | 7 | 7 |
| tension (coast + borders over disk perimeters) | .840 | .790 | .776 | .764 | .747 |

Input coast share 0.33. Mechanism:

1. At strength s the energy is (1 - s) times the position term plus s times the tension (cw 0). At t = 0.8 the position term still has weight 0.2 and holds the north-south chain; at t = 1 it has weight 0, nothing refers to the input, and the chain contracts into a round cluster in the last step (Brazil's share falls from 0.16 to 0.02 in that step alone).
2. A round cluster of 12 equal cells has about two interior cells. Bolivia is interior from the start (coast share 0). The second is Brazil because it is the hub of the input: it borders 9 of the 12 mainland regions (next largest count 5: Argentina, Bolivia, Peru) and lies at the waist between the northern group (Colombia, Venezuela, Guyana, Suriname) and the southern group. Its neighbors can close around it without new contacts; every other coastal region has at most 5 neighbors at an end of the chain.
3. Two early releases open the sea to Paraguay: Argentina-Brazil (Paraguay and Uruguay join), then Uruguay-Brazil (Paraguay and the sea join). Brazil's coast then lies between Suriname and Paraguay in the concave waist of the east coast, the stretch tension shortens first.
4. A coast arc is never released (only region-region borders are), so Brazil keeps a 2 % sliver held by the barrier of protected arcs.

At coast weight 3 and 30 Brazil keeps 0.18 and 0.17 of its perimeter as coast; it is not buried there. The buried state is a local minimum of the path, not the global one: one coast-discount run (e = 0.2) ends with Brazil on the coast at tension 0.7456, below the baseline's 0.7466; arrangements at strength 1, cw 0 differ by about 1 % in tension.

![Continuation steps](brazil_steps.png)

figure: ZC2 after each continuation step at strength 1, cw 0 (top) and cw 30 (bottom).

**Coast discount (the proposed option).** Region-water tension 1 - mu_i, mu_i = e * f_i, f_i the input coast share; e from 0 to 0.6 in steps of 0.05. Not smooth: on South America at cw 0, neighboring e overlap only .20 to .61 (minimum per region 0 to .24) with 2 to 7 flips per step, and Brazil's share jumps between 0.02 and 0.27 without a trend (0.024, 0.046, 0.067, 0.024, 0.049, 0.021, 0.118, ...). At cw 30 the trend is upward (0.17 to 0.28) with 0 to 4 flips per step. On the US: 0 flips, correlation of input and output coast share 0.93 to 0.96 at cw 0, but neighboring e overlap only .57 to .91 (minimum .23 to .73). The discount changes every junction angle of every coastal region at once, so at strength 1 it reselects the whole arrangement.

**Coast floor (alternative; recommended if an option is wanted).** Region i keeps coast of at least q * f_i * 2 sqrt(pi T_i), the share f_i of the perimeter of a disk of its target area; its coast arcs get the barrier protected borders already have. On South America at cw 0, q from 0 to 1 in steps of 0.1: Brazil's share rises steadily (0.024, 0.029, 0.055, 0.081, 0.108, 0.134, 0.156, 0.165, 0.169, 0.180, 0.193), 0 flips over the sweep, neighboring overlap .90 to .99 (one step .73), compactness 0.843 to 0.820, tension +1.2 %. The floor is inactive while below the coast a region already has (cw 30: no change up to q = 0.4; cw 3: up to 0.2); at cw 3 it reselects the arrangement once when it becomes active (q 0.3: overlap .80, min .45). Every region meets the floor up to q = 0.6 on both maps; above that 1 to 10 regions end 5 to 43 % below it (split over arcs by current length, can ratchet down). On the US it is inactive below q = 0.4 and changes compactness by less than 0.005.

![Coast discount on South America](exposure_sa.png)

figure: Coast discount e = 0, 0.2, 0.4, 0.6 at strength 1, cw 0, 3 and 30 (equal-area South America).

![Coast floor on South America](coast_floor_sa.png)

figure: Coast floor q = 0, 0.3, 0.6, 0.9 at the same settings; at cw 0 Brazil reopens to the coast without a change of arrangement.

![Coast discount on the US](exposure_us.png)

figure: Coast discount on the US states.

![Coast floor on the US](coast_floor_us.png)

figure: Coast floor on the US states (q = 0, 0.4, 0.6, 1).

## 4. ZC2 run time

Single runs, 2 numba threads, default: 2.0 / 4.8 / 4.4 / 1.8 s (South America / US / Europe / Africa). Other settings on South America (strength 1 cw 30, strength 1 cw 0, stickiness 0): 5.0 / 3.5 / 9.4 s; US: 8.9 / 9.8 / 5.5 s (next to an M run, may be up to about 20 % slow). Repeats are byte-identical.

Profile, South America default: solver 83 % (LU factorization 25 % of the total, energy 11 %, area projection 9 %, the 95th percentile of step lengths 9 %, clearance 7 %, tangent 7 %). US: solver 54 %, island placement (`assemble`, 961 trial offsets per island with shapely distances) 27 %, mesh building 10 %.

Speed-up variants against the baseline over four settings (default, s1 cw30, s1 cw0, stickiness 0); mean / minimum per-region overlap with the baseline:

| variant | South America time | South America difference | US time | US difference |
|---|---|---|---|---|
| factorization ordering reused across problems of one mesh | -6 to +17 % | .93 to 1.00 (min .88) | -3 to +16 % | .94 to .996 (min .63) |
| energy tolerance 1e-2 before the last step | -0 to -23 % | identical at default and stickiness 0; s1 cw30 .87/.72, s1 cw0 .88/.75 | | |
| iteration cap 300 before the last step | -13 to +16 % | identical except s1 cw30 .67/.15, 3 flips | | |
| movement test 0.3 before the last step | -55 to +13 % | .36 to .97, up to 4 flips | -25 to +75 % | .69 to .98, up to 3 flips |
| 3 continuation steps instead of 5 | -3 to -68 % | .43 to .96, up to 5 flips | -31 to +4 % | .62 to .98, up to 2 flips |

No variant is both faster and unchanged. Even the purely numerical change (reusing the fill-reducing ordering, which only changes rounding) moves the result at strength 1, so ZC2 is sensitive at rounding level there and only bit-exact speed-ups are safe. Candidates, not implemented: vectorized island placement (27 % on the US), `np.percentile` replaced by a two-element partition (9 % on South America; must be checked for bit equality), cached coast-segment queries; together roughly 10 to 30 %.

![ZC2 speed-up variants](zc2_speed.png)

figure: ZC2 speed-up variants on South America at four settings.

## 5. Border cost below 1 (added 2026-12-08)

ZC2 with border cost 2 - stickiness at stickiness 1.25, 1.5, 1.75 (cost 0.75, 0.5, 0.25) against stickiness 1 (cost 1), at the default, strength 1 / coast weight 30 and strength 1 / coast weight 0, on all four maps (36 runs per map set, `data/low_cost.py`, `data/low_figs.py`). All outputs are valid, area error below 1e-7. Change from cost 1 to cost 0.25 in total border length / coast length / compactness / pairs lost:

| setting | South America | US | Europe | Africa |
|---|---|---|---|---|
| default | +11 % / +1 % / .69 to .64 / 2 to 1 | +4 % / 0 % / .64 to .61 / 0 | +7 % / -1 % / .72 to .68 / 0 | +4 % / -1 % / .71 to .67 / 2 to 1 |
| strength 1, cw 30 | +6 % / -3 % / .77 to .74 / 4 | +6 % / -7 % / .69 to .65 / 0 | +12 % / -8 % / .76 to .74 / 0 | +4 % / -1 % / .77 to .73 / 2 |
| strength 1, cw 0 | +17 % / -8 % / .84 to .76 / 2 to 1 | +16 % / -13 % / .72 to .62 / 1 to 0 | +16 % / -9 % / .79 to .70 / 0 | +6 % / -6 % / .83 to .77 / 2 |

- Below cost 1 a shared border is cheaper than coast: regions hold on to their neighbors, borders lengthen, coast shortens, and the whole map rounds into one lump (at strength 1 and coast weight 0, South America and the US become a single disk or oval of cells). It is the mirror image of the effect above cost 1.
- The effect is smooth in total border and coast length on every map (monotone in all cells except South America at strength 1, coast weight 30: 19.8, 20.2, 19.9, 21.0 million). It is as large as the whole range from cost 1 to 1.8 (larger at coast weight 0: border length +16 to +17 % from cost 1 to 0.25 against about -3 % to -18 % from cost 1 to 1.8 for the capped range).
- Per-region compactness falls as regions deform to fill the lump. Topology stays stable except on South America at strength 1 (one swap of the south-eastern regions at cost 0.5, coast weight 30). Run time unchanged (South America 2 to 6 s, US 5 to 13 s, Europe 5 to 18 s).
- Enclosed water: 1 to 4 tiny spots at strength 1, coast weight 0 on the US and Europe at cost 0.5 and lower, as at cost 1.

![Border cost below 1, South America](low_cost_sa.png)

figure: South America, rows: default, strength 1 / cw 30, strength 1 / cw 0; columns: cost 1, 0.75, 0.5, 0.25.

![Border cost below 1, US](low_cost_us.png)

figure: US states, same layout. Europe: low_cost_eu.png, Africa: low_cost_af.png.

## Recommendation

- ZC2 stays the recommended design. Its run time (2 to 10 s per run alone) is not a reason to change it; the earlier 2 to 3 times overhead was mostly parallel load. Keep 5 continuation steps and the solver tolerances; consider only bit-exact speed-ups (island placement first).
- Keep stickiness as cost 2 - stickiness; document that its effect grows with strength.
- If coastal regions should keep their coast at high strength, add a coast floor (q in [0, 1], default 0), not a coast discount.
- Drop M.

## Open decisions

1. Is a coast floor wanted in the library (one more parameter), or is burying at strength 1 and coast weight 0 acceptable as the physics of a free bubble cluster?
2. Keep stickiness although its effect at the default is small, or drop it to simplify the API?
3. Should the bit-exact speed-ups be part of the ZC2 implementation or a separate change?

## Limits

- Single runs per setting; neighbor runs only for M on South America and the default of the small M sweep. The stickiness, discount and floor sweeps use neighboring parameter values as neighbors.
- Timings: single process on a 16-core WSL machine with 7 GB memory; some US and South America timings ran next to another job (noted); M on the US and Africa ran 3 in parallel in the small sweep.
- M: one resolution (70 pixels per square root of the mean area), one set of smoothing widths; components and coarse-to-fine untuned; the small sweep on other maps has 5 runs per map.
- Coast discount and floor: South America and the US only, strength 1 only, untuned.
- The Brazil analysis is one continuation path (5 steps); strength 1 on South America depends on the step count (redesign study).
- Scripts: `data/` (`m2.py`, `m_ladder.py`, `m_islands.py`, `m_maps.py`, `m_maps_an.py` for question 1; `sweep3.py`, `stick_an.py` for 2; `brazil.py`, `exposure.py`, `exposure_an.py` for 3; `zc2.py`, `zc2_speed.py`, `prof_zc2.py`, `prof_m.py` for 4; `figs3.py` for figures). The result pickles are not kept; the scripts regenerate them.
