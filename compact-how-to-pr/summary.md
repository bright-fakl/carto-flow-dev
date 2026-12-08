---
title: "Compact-regions how-to: a stickiness sweep that shows the effect"
description: The stickiness range of compact_coverage is widened (a shared border counts 1 to 5 times a stretch of coast instead of 1 to 2), the default is unchanged, and the how-to sweep is rebuilt on the equal-area South America at default strength and coast weight.
kind: pr
pr: 232
url: https://github.com/bright-fakl/carto-flow/pull/232
topic: flow
project: carto-flow
branch: docs/compact-how-to-sweep
base: main
date: 2026-12-08 01:00
before: main at 858c92a
after: docs/compact-how-to-sweep (2861b22)
inputs: South America as is and as an equal-area map (flow cartogram of a constant column); US states, Europe without Russia, Africa for the measurements. stickiness 1, 0.75, 0.5, 0.25, 0.
---

## Change

- `compaction/problem.py`, `api.py`: a shared border counts `5 - 4 * stickiness` times a stretch of coast (once at 1, 3 times at 0.5, 5 times at 0), linear, finite at 0; the tension weight per ring edge is half of that. Before: `2 - stickiness` (1 to 2 times). Default stays 1.0 and the range stays 0 to 1. `MAX_BORDER_COST = 5` in `problem.py`.
- Default results are unchanged: geometries from `main` and from this branch are byte-equal (WKB) on South America, equal-area South America, US states and Europe without Russia, at default settings and at `stickiness=1.0, strength=0.5, coast_weight=10`.
- `docs/explanations/compaction.md`, docstrings, CHANGELOG state the new weight. Three new tests in `tests/test_compaction.py`: the mapping (1, 3, 5, strictly monotone), the default equals `stickiness=1.0`, borders strictly shorten at 1, 0.5, 0.
- `docs/how-to/compact-regions.ipynb`: the "Stickiness" section moves after "Equal Areas"; sweep on the equal-area South America at default `strength` and `coast_weight`, `cut_thin_arms=False`, stickiness 1, 0.75, 0.5, 0.25, 0, one row with shared axes and scale, printing borders, coast, compactness and the parted pairs. The text says the thin-arm test cuts thin arms at every value, hence the example turns it off.

## Why the old range was too small

A shared border counted 1 to 2 times a stretch of coast, a factor of two that the coast pull (`coast_weight` 30), the position pull (`strength` 0.3) and the release rules swamped: borders changed by 6 to 8 % across the whole range. Raising `strength` to 0.95 and `coast_weight` to 0 showed an effect only by rounding all regions into blobs.

![Old sweep: South America as is, default settings, stickiness 1, 0.5, 0.2](before_old_sweep.png)

figure: Before. Old sweep, South America as is, default settings; the panels are nearly identical.

![Previous version: equal-area South America, default settings, former cost range 1 to 2](after_v2_default_cost2.png)

figure: Equal-area South America with the former cost range (1 to 2 times); the effect is subtle.

![New sweep: equal-area South America, default settings, cost range 1 to 5, stickiness 1, 0.75, 0.5, 0.25, 0](after_new_sweep.png)

figure: After. Border cost range 1 to 5 times a stretch of coast: borders fall from 25,522 to 19,995 km, the coast lengthens from 25,132 to 33,818 km, regions pull apart along the coast and Brazil's tentacles narrow.

## Result

Equal-area South America, `cut_thin_arms=False` (input: borders 33,882 km, coast 34,342 km, compactness 0.47):

| stickiness | borders (km) | coast (km) | compactness | parted pairs |
|---|---|---|---|---|
| 1 | 25,522 | 25,132 | 0.66 | none |
| 0.75 | 23,484 | 26,914 | 0.68 | Chile-Peru |
| 0.5 | 22,184 | 29,537 | 0.68 | Chile-Peru |
| 0.25 | 20,783 | 32,608 | 0.67 | Chile-Peru |
| 0 | 19,995 | 33,818 | 0.67 | Chile-Peru |

Borders fall 22 % and the coast rises 35 %, monotone at every step; displacement rises from 0.04 to 0.12 region sizes. US states, Europe without Russia and Africa are clean and monotone with no new holes (Africa has one hole and one warning at stickiness 1 as well); area error at most 3e-8; run time unchanged.

**Candidates.** Linear cost ranges 1 to 5, 1 to 7, 1 to 10 and 1 to 20, and geometric ones (5, 7, 10 to the power 1 - stickiness):
- 1 to 10 and 1 to 20: nine pairs part at once at stickiness 0 on South America (displacement 0.27), the US gets a hole and area error 2e-6 at 1 to 20 and with the thin-arm cut on at 1 to 10, and Europe's pair count is not monotone.
- 1 to 7 and geometric 7 and 10: the US gets a hole and area error 2e-6 at stickiness 0 (geometric 10 collapses South America).
- 1 to 5 is the largest range without these defects.

**Brazil's links do not release one by one.** With the thin-arm cut on, Brazil's links to the west (Colombia, Peru, Venezuela) are cut at every stickiness, including 1, by a test that does not depend on stickiness. With it off, a border is released only when it falls below 0.05 times the square root of the smaller area and below half its start length; up to a cost of 5 times no Brazil border gets there, and at about 10 times the whole map falls apart at once. The pair count is not a smooth function of the cost. Progressive release would need a release rule that depends on stickiness; that is not part of this PR.

Run time of the notebook: 47 s locally (58 s before). Full tests 2222 passed; all CI checks pass.

Open points: whether to show `cut_thin_arms=True` on this map as a second row (about 20 s); whether a release rule that depends on stickiness is wanted (a change of the algorithm that needs its own measurement); whether 5 is acceptable as the maximum.
