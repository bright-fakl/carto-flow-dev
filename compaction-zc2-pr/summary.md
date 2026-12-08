---
title: "compact_coverage: continuous release with continuation (ZC2)"
description: compact_coverage releases borders and zips collapsed arms continuously and reaches the requested parameters in five continuation steps; adds the release parameter, removes cut_thin_arms, replaces stickiness by the signed adhesion parameter (border cost 1 - 0.8 * adhesion). Results are bit-identical to the prototype of the redesign study; run time on the US and Europe at strength 1 is above main.
kind: pr
pr: 233
url: https://github.com/bright-fakl/carto-flow/pull/233
topic: flow
project: carto-flow
branch: feat/compaction-zc2
base: main
date: 2026-12-08 19:00
before: main at 858c92a
after: feat/compaction-zc2 (draft)
inputs: equal-area South America, US states, Europe without Russia, Africa; default (strength 0.3, coast weight 30), strength 1 / coast weight 30, strength 1 / coast weight 0.
---

## Change

- New parameter `release` (0.01 to 0.2, default 0.05): length and width thresholds, relative to the square root of the area, below which borders are released and collapsed arms are zipped.
- `cut_thin_arms` removed (the unreleased 3.0.0 section lists `compact_coverage` under Added, so no deprecation).
- `stickiness` is replaced by `adhesion` in [-1, 1], default 0: a shared border costs 1 - 0.8 * adhesion stretches of coast (1.8 at -1, 1 at 0, 0.2 at +1), inside the stable range at both ends, no cap. Negative values part regions along the coast, positive values hold them together and round the map into one lump. Signature: `compact_coverage(gdf, strength, coast_weight, adhesion, release, allow_split, *, target_areas)`.
- The engine reaches the requested parameters in five continuation steps. Removed: chord test for tips, retraction budgets, the 120-iteration cap after a retraction, the solver's early return on a short border, the half-of-start-length rule.
- Bit-exact speed-ups: batched island placement, a two-element partition for the 95th percentile of step lengths (both asserted equal to the old code in tests).
- How-to notebook, explanation page, changelog and compaction figures rebuilt. The coast floor is a follow-up PR.

## Verification against the prototype

All 12 runs (4 maps, 3 settings) are WKB-identical to the prototype of the redesign study before and after the speed-ups. Every output geometry is valid. Compaction tests: stickiness monotonicity at strength 1, border cost mapping and cap, `release` validation and effect, 120-degree junctions on a brick wall at strength 1 and coast weight 0 (mean deviation about 1 degree), zip of a collapsed spike. Full suite 2,227 passed.

| run | compactness main / new | pairs lost main / new |
|---|---|---|
| South America default | .712 / .694 | 5 / 2 |
| South America s1 cw0 | .782 / .843 | 4 / 2 |
| South America s1 cw30 | .720 / .774 | 2 / 4 |
| US default | .651 / .644 | 0 / 0 |
| US s1 cw0 | .708 / .718 | 0 / 1 |
| Europe default | .723 / .716 | 0 / 0 |
| Europe s1 cw0 | .787 / .786 | 0 / 0 |
| Africa default | .760 / .706 | 2 / 2 |
| Africa s1 cw0 | .850 / .827 | 1 / 2 |

Area error at most 7e-5 (South America default). Enclosed water: the new US runs leave 3 tiny enclosed spots at strength 1, coast weight 0 and 1 at coast weight 30 (main leaves none; the prototype does the same).

## Adhesion

Change against adhesion 0 in total border length / coast length, at adhesion -1 / -0.5 / +0.5 / +1.

| map | default: borders | default: coast | strength 1, coast weight 0: borders | strength 1, coast weight 0: coast |
|---|---|---|---|---|
| South America | -1.8 / -7.2 / +6.3 / +12.5 % | +2.4 / +2.9 / +0.8 / -0.8 % | -10.5 / -8.6 / +7.5 / +17.4 % | +20.5 / +8.6 / -6.1 / -8.0 % |
| US | -2.3 / -1.3 / +1.7 / +4.2 % | +1.4 / +0.6 / -0.5 / -0.4 % | -12.1 / -5.6 / +7.2 / +18.1 % | +25.3 / +11.6 / -7.0 / -14.1 % |
| Europe | -4.9 / -2.7 / +3.1 / +8.7 % | +2.7 / +1.2 / -0.4 / -1.4 % | -18.2 / -7.9 / +9.3 / +22.4 % | +18.6 / +6.5 / -6.4 / -11.7 % |
| Africa | -2.3 / -1.1 / +1.7 / +5.0 % | +0.6 / +0.4 / 0 / -0.7 % | -6.7 / -3.3 / +3.2 / +6.9 % | +13.4 / +5.3 / -3.4 / -6.1 % |

Adhesion +1 on the four maps (default and strength 1 / coast weight 0): valid geometry in all 8 runs, area error at most 3.8e-6, enclosed water only slivers (largest 4e-6 of the total area, Europe at strength 1 / coast weight 0 with 7 slivers). Pairs lost +1 / 0: South America 1 / 2 and 1 / 2, US 0 / 0 and 0 / 1, Europe 0 / 0 and 2 / 0, Africa 1 / 2 and 2 / 2. Run time +1 / 0: Europe at strength 1 / coast weight 0 11.0 / 6.9 s, others within 20 % or faster.

South America at the default strength is not monotonic for negative adhesion (borders -1.8 % at -1 but -7.2 % at -0.5, a different set of borders is released; the run at -1 takes 7.4 s against about 2 s). All strength 1 / coast weight 0 series are monotonic. The US at adhesion +1, strength 1, coast weight 0 rounds into one lump and squeezes the small northeastern states thin.

![Adhesion -1, 0, +1 on South America and the US](compaction_adhesion_sa_us.png)

figure: adhesion -1, 0 and +1 on South America and the US, at the default and at strength 1 / coast weight 0.

## Run time

Seconds, single runs alone in one process, 2 numba threads, minimum of 2 passes; default / strength 1 coast weight 0 / strength 1 coast weight 30.

| map | main | ZC2 final |
|---|---|---|
| South America | 2.7 / 2.4 / 2.3 | 1.8 / 2.4 / 3.5 |
| US | 5.6 / 4.4 / 4.9 | 4.1 / 7.1 / 6.6 |
| Europe | 5.1 / 2.1 / 7.4 | 3.9 / 6.8 / 12.1 |
| Africa | 3.8 / 4.2 / 3.5 | 1.5 / 1.2 / 1.5 |

The speed-ups themselves give 2 to 9 %. At strength 1 the US and Europe take up to 3 times main's time; South America at default strength with coast weight 0 takes about 14 s (how-to sweep).

## Visual check

Main (top) against the new engine (bottom) at the three settings, with compactness, pairs lost and time in each panel.

![South America](compaction_zc2_sa.png)

figure: equal-area South America.

![US](compaction_zc2_us.png)

figure: US states.

![Europe](compaction_zc2_eu.png)

figure: Europe without Russia.

![Africa](compaction_zc2_af.png)

figure: Africa.

## Open points

1. Cut sets are not nested in `release`: on equal-area South America at strength 0.6, release 0.05 cuts Argentina-Brazil, Chile-Peru and Uruguay-Brazil, and 0.1 cuts Brazil-Colombia, Brazil-Venezuela and Chile-Peru. The how-to says so.
2. Run time at strength 1 on the US and Europe is above main (see above).
3. Not done: full `mkdocs build -s` (the notebook executes with nbconvert and the figure script ran).
