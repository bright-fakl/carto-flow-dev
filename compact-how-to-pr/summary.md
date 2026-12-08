---
title: "Compact-regions how-to: a stickiness sweep that shows the effect"
description: The stickiness sweep of the how-to is rebuilt on the equal-area South America with strength 0.95 and coast_weight 0, over five values; borders shorten and coast lengthens monotonically and regions visibly round off. Docs only.
kind: pr
pr: 232
url: https://github.com/bright-fakl/carto-flow/pull/232
topic: compaction
project: carto-flow
branch: docs/compact-how-to-sweep
base: main
date: 2026-12-08 01:00
before: main at 858c92a
after: docs/compact-how-to-sweep (3cfb5ee)
inputs: South America as is and as an equal-area map (flow cartogram of a constant column); US states, Europe without Russia, Africa for the measurements. stickiness 1, 0.75, 0.5, 0.25, 0.
---

## Change

- One file, `docs/how-to/compact-regions.ipynb`. The "Stickiness" section moves after "Equal Areas" so it reuses that map. Old sweep: South America as is, default settings, three values. New sweep: equal-area South America, `strength=0.95`, `coast_weight=0`, input plus five values in one row with shared axes and scale; titles show compactness; a table prints border and coast lengths in km.
- Text: stickiness is the cost of a shared border relative to coast (the same at 1, twice as much at 0). Lower values give shorter borders, regions that round off one by one and part along the coast. The default strength holds most regions in place, so the example raises it.
- Outputs are stripped (repository convention). No CHANGELOG entry (docs only).

## Why the old sweep looked flat

A shared border costs 2 minus stickiness stretches of coast (1 at stickiness 1, 2 at 0). It changes only the border cost. The pull toward the original positions (weight 1 minus `strength`, default strength 0.3) and the coast pull (`coast_weight` 30) are unchanged, and Brazil dominates the map. Old cell, values 1, 0.5, 0.2: borders 14,408 / 13,813 / 13,551 km (-6 %), coast +4 %, compactness 0.78 / 0.80 / 0.80, no neighbor pair changes.

![Old sweep: South America as is, default settings, stickiness 1, 0.5, 0.2](before_old_sweep.png)

figure: Before. Old sweep, South America as is, default settings; the three panels are nearly identical.

![New sweep: equal-area South America, strength 0.95, coast_weight 0, stickiness 1, 0.75, 0.5, 0.25, 0](after_new_sweep.png)

figure: After. New sweep on the equal-area map; borders shorten from 20.7 to 16.4 thousand km and coast lengthens from 22.3 to 30.3 thousand km as stickiness falls from 1 to 0; regions round off and part along the coast.

## Result

Equal-area South America, `strength=0.95`, `coast_weight=0` (lengths in 1000 km; the input has borders 33.9, coast 34.3):

| stickiness | compactness | borders | coast | parted / met |
|---|---|---|---|---|
| 1 | 0.77 | 20.7 | 22.3 | 2 / 2 |
| 0.75 | 0.77 | 20.3 | 23.1 | 1 / 1 |
| 0.5 | 0.80 | 19.5 | 23.9 | 2 / 2 |
| 0.25 | 0.82 | 17.2 | 27.1 | 4 / 3 |
| 0 | 0.80 | 16.4 | 30.3 | 3 / 1 |

Borders fall and coast rises monotonically (-21 % and +36 %); compactness is not monotone, so the text makes no claim about it. Adding `target_areas="one"` to this map gives a reversal at 0.75 (borders 19.3 / 19.9 / 19.3 / 18.0 / 16.0); the notebook does not pass it.

Real maps at `strength=0.95`, `coast_weight=0`: borders and coast lengths and compactness are strictly monotone for South America, US states, Europe without Russia and Africa (borders for example 28.3 to 23.9 for the US, 51.7 to 45.4 for Africa), with no overlaps and no holes. At default settings (strength 0.3, `coast_weight` 30) the effect is small on all of them (US borders 29.0 to 28.2, compactness 0.651 to 0.665 from 1 to 0). Equal areas are not needed for monotonicity: they make the change visible as near-circular regions, but equal-area runs are noisier in compactness and neighbor pair changes (equal-area Europe at default settings gave an outlier). Area error is at most 1e-7; each call takes 2 to 10 s independent of stickiness.

## Checks

All CI checks pass, including check-docs (7 min 29 s). The notebook runs in 62 s locally (58 s before); pre-commit passes.

Open points: whether to add a row at default settings for contrast (about 20 s more run time), and whether the compaction explanation page should state that the effect grows with strength.
