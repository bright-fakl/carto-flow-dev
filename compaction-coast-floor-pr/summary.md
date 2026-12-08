---
title: "compact_coverage: coast floor"
description: New coast_floor parameter (0 to 1, default 0) that keeps each region's coast at a minimum share of a round region's perimeter; identical to the ZC2 branch at 0 and to the prototype above 0; smooth on South America at coast weight 0, a one-time reselection at coast weight 3, a soft target above 0.4.
kind: pr
pr: 236
url: https://github.com/bright-fakl/carto-flow/pull/236
topic: flow
project: carto-flow
branch: feat/compaction-coast-floor
base: feat/compaction-zc2
date: 2026-12-08 22:00
before: feat/compaction-zc2 (PR 233)
after: feat/compaction-coast-floor (draft; base to be changed to main once 233 is merged)
inputs: equal-area South America (strength 1, coast weight 0, 3, 30), US states, Europe without Russia, Africa (identity checks).
---

## Change

- New parameter `coast_floor` q in [0, 1], default 0 (off). Region i keeps a coast of at least q * f_i * 2 sqrt(pi T_i): f_i is the share of its input perimeter that is coast, 2 sqrt(pi T_i) the perimeter of a disk of its target area T_i. The floor is split over the region's coast arcs in proportion to their length at the start of each round and enforced by the barrier that protects borders (at most 0.9 of the arc length). Regions without input coast get no floor.
- Signature: `compact_coverage(gdf, strength, coast_weight, adhesion, release, coast_floor, allow_split, *, target_areas)`.
- Documented as a soft target: held within about 10 % up to q of about 0.4, up to about 45 % below the floor above that.
- Explanation page, docstring, changelog and a how-to section (equal-area South America, strength 1, coast weight 0, q = 0, 0.5, 1) added.

## Verification

- q = 0: WKB-identical to PR 233 in 8 of 8 runs (four maps, default and strength 1 / coast weight 0), with the parameter omitted and with `coast_floor=0.0`.
- q > 0: WKB-identical to the prototype of the follow-up study in 30 of 30 runs (South America and US, strength 1, coast weight 0, 3, 30, q = 0.2 to 1).
- Full suite 2,233 passed; ruff, mypy, pre-commit clean. New tests: range, inactive floor equals omitted, floor held within 10 % at q = 0.25 and 0.5 on a region with a sawtooth coast, coast share not falling with q, determinism. No small synthetic case buried a coastal region at strength 1 / coast weight 0, so the test uses a sawtooth coast.

## Measurements (strength 1)

Brazil's coast share on South America (input 0.33), q = 0 / 0.2 / 0.4 / 0.6 / 0.8 / 1; flips between neighboring q values (0.2 to 1); regions below 0.95 times their floor:

| coast weight | Brazil's coast share | flips | regions below 0.95 x floor |
|---|---|---|---|
| 0 | 0.024 / 0.055 / 0.108 / 0.156 / 0.169 / 0.193 | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 2 / 3 |
| 3 | 0.184 / 0.184 / 0.075 / 0.129 / 0.133 / 0.161 | 0 / 0 / 0 / 2 / 0 | 0 / 1 / 1 / 2 / 4 |
| 30 | 0.166 / 0.166 / 0.166 / 0.163 / 0.190 / 0.193 | 0 / 0 / 0 / 0 / 0 | 0 / 0 / 1 / 2 / 4 |

- Coast weight 0: Brazil's share rises steadily with q, no flips, compactness 0.843 to 0.820, neighbor overlap (mean / min per-region IoU) .94/.91, .82/.61, .87/.66, .94/.89, .73/.47.
- Coast weight 3: the floor reselects the arrangement once when it becomes active (q = 0.4: IoU .76/.42); Brazil's share drops from 0.184 to 0.075 there and then rises. This is not smooth.
- Coast weight 30: inactive up to q = 0.4.
- At q = 1 the worst region keeps 0.68, 0.57 and 0.63 of its floor (coast weight 0 / 3 / 30).
- US: identical to q = 0 at q = 0.2 (coast weight 3 and 30), active from 0.4, 0 to 2 flips per step, compactness within 0.006; at q = 1, 6 to 10 states below 0.95 x floor (worst 0.67 to 0.70). Europe: identical up to q = 0.4 (coast weight 0 and 3) and 0.6 (30), 0 to 2 flips per step; at q = 1, 2 to 6 regions below (worst 0.66 to 0.74).
- Adhesion -1 / 0 / +1 at q = 0.5, coast weight 0: Brazil 0.097 to 0.120, 0.024 to 0.134, 0.045 to 0.085; South America 0 flips, US 0 / 3 / 0 flips.
- At the default settings q = 0.5 changes nothing; q = 1 changes the US (IoU .99/.95) and Europe (.97/.86) slightly.
- Run time q = 0 / 0.5 / 1 (s): South America strength 1 / coast weight 0 2.4 / 2.2 / 2.3; US 7.2 / 5.9 / 6.0; Europe 7.1 / 7.3 / 10.2.

![South America](coast_floor_sa.png)

figure: South America, rows coast weight 0 / 3 / 30, columns q = 0 / 0.5 / 1; regions below 0.95 x floor are hatched. US: coast_floor_us.png.

![Coast share per region](coast_share_sa.png)

figure: coast share of each South American region against q at the three coast weights.

## Open points

1. Stronger enforcement: raising the barrier cap from 0.9 to 1.0 of the arc length removes most of the shortfall (worst ratio 0.96 or better on South America, 0.84 or better on the US and Europe; Brazil 0.262 at q = 1), but changes Europe already at q = 0.2 where the floor is inactive at the end (IoU .74/.17 at coast weight 30). Cause: Great Britain's coast counts toward its share but, being a closed loop, carries no part of the floor, so the whole floor lands on Northern Ireland. It would need the share to count only coast that can carry the floor. Not adopted.
2. A region can still lose its coast through a thin-arm cut; the floor does not prevent it.
3. The base of the PR has to be changed to main after PR 233 is merged.
