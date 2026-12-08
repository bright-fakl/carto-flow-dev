---
title: "compact_coverage: coast floor"
description: New coast_floor parameter (0 to 1, default 0) that adds a one-sided restoring force on coast below a floor of a share of a round region's perimeter; identical to the ZC2 branch at 0; Brazil's coast share rises smoothly with the floor at coast weight 0.
kind: pr
pr: 236
url: https://github.com/bright-fakl/carto-flow/pull/236
topic: flow
project: carto-flow
branch: feat/compaction-coast-floor
base: feat/compaction-zc2
date: 2026-12-09 04:00
before: feat/compaction-zc2 (PR 233)
after: feat/compaction-coast-floor (draft; base to be changed to main once 233 is merged)
inputs: equal-area South America (strength 1, coast weight 0, 3, 30), US states, Europe without Russia, Africa (identity checks).
---

## Change

- New parameter `coast_floor` q in [0, 1], default 0 (off). Region i has a floor F_i = q * f_i * 2 sqrt(pi T_i): f_i is the share of its input perimeter that is coast, 2 sqrt(pi T_i) the perimeter of a disk of its target area T_i. A region whose coast C_i is below F_i adds `strength / norm * 1.0 * (F_i - C_i)` to the energy (a linear hinge, one-sided restoring force on coast; the weight is an internal constant). Regions without input coast have no floor. The first version of this PR was a barrier on the coast arcs; the study of the penalty force replaced it.
- Signature: `compact_coverage(gdf, strength, coast_weight, adhesion, release, coast_floor, allow_split, *, target_areas)`.
- Documented as a soft target: regions end at their floor or within a few percent, up to about 10 % below where their coast meets neighbors that pull hard.
- Explanation page, docstring, changelog and a how-to section (equal-area South America, strength 1, coast weight 0, q = 0, 0.5, 1) updated.

## Verification

- q = 0: WKB-identical to PR 233 in 8 of 8 runs (four maps, default and strength 1 / coast weight 0).
- q > 0: WKB-identical to the stored `lin 1` runs of the penalty study in 35 of 35 (South America at three coast weights, US and Europe at strength 1 / coast weight 0 and at the default, q = 0.2 to 1).
- Finite-difference test of the penalty gradient and of the total energy (half the regions below the floor) passes. At C = F the gradient is taken as zero; no problem with the solver, line search or convergence (at most 16 rounds and 4,069 iterations).
- Full suite 2,234 passed; ruff, mypy, pre-commit clean. Tests: range, inactive floor equals omitted, floor held within 10 % on a region with a sawtooth coast (ratio 1.000 at q 0.5, 0.75 and 1), coast share not falling with q, determinism.

## Measurements (strength 1)

| coast weight | Brazil's coast share, q = 0 / 0.2 / ... / 1 | pair flips between neighboring q | regions below 0.95 x floor |
|---|---|---|---|
| 0 | .024 / .055 / .105 / .151 / .195 / .232 | 0 / 0 / 0 / 0 / 0 | 0 at every q |
| 3 | .184 / .184 / .167 / .143 / .150 / .193 | 0 / 0 / 2 / 0 / 0 | 0 at every q |
| 30 | .166 / .166 / .166 / .163 / .201 / .224 | 0 / 0 / 0 / 0 / 3 | 0 at every q |

- Brazil's input coast share is 0.33; the share reachable at an exactly held floor is about 0.23 at q = 1 because the floor is relative to a disk perimeter.
- Compactness at q = 1 (q = 0): .797 (.843), .753 (.781), .737 (.774) for coast weight 0 / 3 / 30.
- The hinge keeps interior borders: it does not make Brazil detach from neighbors (see the penalty and release studies).
- US (strength 1, coast weight 0): unchanged at q = 0.2, 0 to 2 flips per step, no state below 0.95 x floor. Europe: unchanged up to q = 0.6, 0 flips; one region below 0.95 x floor at q = 0.8 and 1 (worst 0.94, 0.90). At the default settings the US and Europe are unchanged up to q = 0.8; at q = 1 IoU against q = 0 is .98 / .91 (US) and .995 / .98 (Europe) with 0 flips.
- Run time q = 0 / 0.5 / 1 (s, strength 1 / coast weight 0): South America 2.7 / 1.8 / 1.3; US 7.7 / 7.1 / 4.9; Europe 7.3 / 7.7 / 5.9.

![South America](coast_floor_sa.png)

figure: South America, rows coast weight 0 / 3 / 30, columns q = 0 / 0.5 / 1; regions below 0.95 x floor are hatched. US: coast_floor_us.png.

![Coast share per region](coast_share_sa.png)

figure: coast share of each South American region against q at the three coast weights.

## Related studies

- [compaction-coast-floor-penalty-study](https://bright-fakl.github.io/carto-flow-dev/compaction-coast-floor-penalty-study/): barrier, hinge, spring, coast discount.
- [compaction-floor-release-study](https://bright-fakl.github.io/carto-flow-dev/compaction-floor-release-study/): the floor and `release` are independent controls; `release` is the rough axis.

## Open points

1. A region can still lose coast through a thin-arm cut; the floor does not prevent it.
2. The base of the PR has to be changed to main after PR 233 is merged.
