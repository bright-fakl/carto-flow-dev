---
title: "Compact-regions how-to: a stickiness sweep that shows the effect"
description: The stickiness sweep of the how-to is rebuilt on the equal-area South America at default strength and coast weight with the thin-arm cut off, over five values; borders shorten and the coast lengthens monotonically. Stickiness does not decide which neighbors part. Docs only.
kind: pr
pr: 232
url: https://github.com/bright-fakl/carto-flow/pull/232
topic: flow
project: carto-flow
branch: docs/compact-how-to-sweep
base: main
date: 2026-12-08 01:00
before: main at 858c92a
after: docs/compact-how-to-sweep (f98914a)
inputs: South America as is and as an equal-area map (flow cartogram of a constant column); US states, Europe without Russia, Africa for the measurements. stickiness 1, 0.75, 0.5, 0.25, 0.
---

## Change

- `docs/how-to/compact-regions.ipynb`: the "Stickiness" section moves after "Equal Areas" and reuses that map. Old sweep: South America as is, default settings, three values (1, 0.5, 0.2). New sweep: equal-area South America, default `strength` and `coast_weight`, `cut_thin_arms=False`, input plus stickiness 1, 0.75, 0.5, 0.25, 0 in one row with shared axes and scale; it prints borders, coast, compactness and the parted pairs per value.
- Text: stickiness is the cost of a shared border relative to coast (the same at 1, twice as much at 0). Lower values give shorter borders and a longer coast, and regions drift further from their shapes. Which neighbors part does not depend on stickiness (thin arms and very short borders are released at every value), so the example turns the thin-arm cut off.
- `docs/explanations/compaction.md`: the thin-arm sentence says the test does not depend on `strength` or `stickiness`.
- Outputs are stripped; no CHANGELOG entry (docs only).

## Why the old sweep looked flat, and why stronger settings did not help

A shared border costs 2 minus stickiness stretches of coast. It changes only the border cost. The pull toward the original positions (default `strength` 0.3) and the coast pull (`coast_weight` 30) are unchanged, and Brazil dominates the map. Old cell: borders -6 %, coast +4 %, no neighbor pair changes. The first version of this PR used `strength=0.95` and `coast_weight=0`; it made the effect visible only by rounding every region into a blob (compactness 0.77 to 0.82), which hides the effect of stickiness.

![Old sweep: South America as is, default settings, stickiness 1, 0.5, 0.2](before_old_sweep.png)

figure: Before. Old sweep, South America as is, default settings; the three panels are nearly identical.

![New sweep: equal-area South America, default settings, thin-arm cut off, stickiness 1, 0.75, 0.5, 0.25, 0](after_new_sweep.png)

figure: After. New sweep, equal-area South America at default settings with the thin-arm cut off; borders shorten from 25,524 to 23,550 km and the coast lengthens from 25,155 to 27,019 km as stickiness falls from 1 to 0.

![Previous version: strength 0.95, coast_weight 0](after_v1_strength095.png)

figure: Previous version of the sweep (strength 0.95, coast_weight 0), shown for comparison; the regions round off into blobs.

## Result: stickiness does not break Brazil's narrow links

Expectation: with equal areas, Brazil's narrow connections to the western countries are released as stickiness falls. Measured on the equal-area South America (23 input pairs; input borders 33,882 km, coast 34,342 km, compactness 0.475):

| setting | k=1 | k=0 |
|---|---|---|
| default, thin-arm cut off: compactness / displacement / borders / coast | 0.663 / 0.043 / 25,522 / 25,132 | 0.682 / 0.087 / 23,484 / 26,914 |
| default, thin-arm cut off: pairs lost | none | Chile-Peru (from k=0.75 down) |
| default, thin-arm cut on: pairs lost | Bolivia-Chile, Brazil-Colombia, Brazil-Peru, Brazil-Venezuela, Chile-Peru | the same five plus Argentina-Brazil and Brazil-Uruguay at k<1 |

- Displacement is in units of the mean region size. All four metrics are strictly monotone with the cut off; the visual difference is subtle.
- The pairs that part come from the thin-arm test and the release of very short borders. Neither depends on stickiness. With the cut off, no Brazil link parts at moderate settings.
- Across `strength` 0.3 to 0.95 and `coast_weight` 0 to 30, the pair count lost never grows as stickiness falls; at weak coast weight (3 to 10) it is non-monotone. Settings with displacement below about 0.15 never break a Brazil link through stickiness; at near-extreme settings (for example 0.9 and 10) Boli-Chil and Braz-Colo part at isolated values.
- `compact_coverage` rejects stickiness outside 0 to 1.
- With the cut on, gained pairs also appear (Bolivia-Guyana, Guyana-Peru, Peru-Venezuela) and pair breaking is chaotic.
- Run time: 1 to 2 s per call with the cut off, 2 to 5 s with it on. The notebook runs in 52 s locally (58 s before). All CI checks pass, including check-docs.

Open points: a separate demonstration of `cut_thin_arms` True against False on this map (five Brazil pairs part with it on), which could replace the US panhandle in the Thin Arms section; and whether a stronger stickiness example (0.7 and 10) is wanted despite its larger drift.
