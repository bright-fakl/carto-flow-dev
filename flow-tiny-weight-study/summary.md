---
title: Flow cartogram - why a region of tiny weight stops short of its target
description: The error floor (error_floor, 1e-3 of the mean target area) caps both the stopping test and component_scaling="flow"; the history of the floor, and two rules that lift it for regions with a positive value compared with main.
kind: exploration
url: https://github.com/bright-fakl/carto-flow/issues/361
topic: flow
project: carto-flow
date: 2026-12-22
related: flow-area-floor-pr
before: regions.png
after: regions.png
inputs: bundled world data (176 regions, population; GDP as a second column), sphere and EPSG:8857; synthetic square coverages with one or more tiny weights
status: led-to
closed: 2026-12-26 23:27
---

Investigation of issue 361. No library change.

## Cause

`MorphOptions.error_floor` (default `1e-3`) raises both the current and the target area of a region to `error_floor * mean(target areas)` before an error is computed. The floor also enters the target of `component_scaling="flow"`. A region whose target is below the floor therefore

- counts as on target once its area is within `max_tol` of the **floor**, which is why the status is `converged` and the reported maximum error is 10 %;
- if it is its own landmass, is scaled by the component field only **to the floor**.

The world data have a mean target share of 1/176, so the floor is a share of 5.7e-6. Antarctica's target is 0.10 of the floor and the Falklands' 0.08. Both end at 1.00 times the floor on the sphere: 9.7 and 12.8 times their targets. This also explains the `grid=512` result in the issue (8.9 times the target), because the floor does not depend on the grid.

![Antarctica and the Falklands: input, main, candidate](regions.png)

Input outlines in equal-area kilometers; the two result columns share a much smaller scale. The dashed circle has the target area.

![Whole world: input, main, candidate](world.png)

It happens in the plane too. In EPSG:8857 with `component_scaling="flow"`: Antarctica 10.7 and Falklands 13.0 times the target. In the synthetic cases the final area is the floor for every weight below 1e-3 (all other weights 1), on grids of 64, 256 and 512 cells, with exact and with center rasterization.

![Final area over target against the weight](sweep.png)

![One tiny square: input, main, candidate](synthetic.png)

The collapsed square looks the same at 9 and at 0.9 times its target, because both areas are thin arms of almost no width.

## The two uses of the floor (world, component_scaling="flow")

| True target used in | Sphere | EPSG:8857 |
|---|---|---|
| neither (main) | converged, 2 regions off | converged, 2 off |
| error metrics only | stalled, 4 off (Antarctica 9.1x) | stalled, 4 off (9.7x) |
| component scaling only | converged, 0 off | converged, 0 off |
| both (candidate) | converged, 0 off | converged, 0 off |

"Off" means more than 10 % from the true target. Changing the component target alone is not enough in general: on the synthetic separate landmass the stopping test still ends the run at the floor (weight 1e-4: 9.3 times the target).

## Candidates

1. **Floor of a region with a positive value: `min(floor, target / 4)`; true target in the component scaling.** A value of 0 keeps the floor. The quarter keeps an undershoot visible (with `min(floor, target)` an area below the target reads as exact; measured 0.81 to 0.85 times the target reported as converged).
2. Lower default `error_floor` (1e-6). Puts the population data on target (converged, 0 off), but the limit only moves: it is arbitrary and a weight far below it fails as before.
3. `error_floor=0`. On target for the population data, but a region of value 0 then has an infinite error, so it cannot be the default.
4. Keep the geometry, report the true error or count these regions in `n_unresolved`. Not tried.

Candidate 1, measured (sphere, `component_scaling="flow"`, default grid unless stated):

| Case | main | candidate 1 |
|---|---|---|
| World, population | converged at 420; Antarctica 9.67x, Falklands 12.82x | converged at 288; 1.08x, 1.02x |
| `dt=0.18` / `0.22` | converged at 265 / 236; both off | converged at 307 / 273; 0 off |
| EPSG:8857 | converged at 436; 10.7x, 13.0x | converged at 469; 0 off |
| Antarctica and Falklands set to 1 | converged; about 43 000x | converged at 319; 0 off |
| Four more countries set to 100 | not converged; reported max 37 % while true errors reach 626x | not converged; Algeria 119x and Mongolia 519x, reported as such |
| Four countries set to 0 | converged at 416 (at `dt` 0.18 and 0.22: not converged) | not converged; all regions with a value within 10 % except 0 to 1 small ones |
| World, GDP | stalled; 21 off | stalled; 21 off (Falklands 2.2x instead of 40x, W. Sahara 4.3x instead of 3.7x) |

The flow and Voronoi tests of the repository pass with candidate 1 (815 passed, 2 skipped).

## A second, separate limit

Without the floor, a region can still fail to reach a target far below one grid cell. It occurs where component scaling cannot help: the region is not its own landmass, or `component_scaling` is off.

- World, population, sphere, no component scaling: Antarctica ends 21 to 22 times its target with the floor on or off; main reports a maximum error of 87 %, the candidate 1771 %.
- EPSG:8857, no component scaling: the run stalls on main and on the candidate, 16 regions off, Antarctica several hundred times.
- Synthetic: a 4 x 4 region with weight 1e-4 stalls at 12.7 times the target; with the stall rule off it reaches 3.6 times after 4000 iterations, with 16 invalid regions.
- Eight squares of weight 1e-4 at once: candidate 1 runs all 1500 iterations and ends at 0.6 to 3.2 times the targets with 2 invalid regions (main: converged at 152, 2.8 to 9.6 times). At weight 1e-6 they stay at 200 to 800 times.

![A large region with a tiny weight, candidate 1](limit.png)

The likely reason is that the velocity field is resolved at the size of a grid cell, so it hardly contracts a region much smaller than a cell. This is not verified.

## Ruled out as the cause of the reported case

- Grid resolution and rasterization: same result on 64, 256 and 512 cells and with `density_rasterization="center"`.
- Outside or ocean cells: the floor appears for a square surrounded on all sides by other regions.
- Density smoothing and modulation: none is active by default.
- The velocity field itself: with the floor lifted, the same field brings both regions on target.
- `component_scaling="prescale"` on the sphere is not affected (Antarctica 0.97x): it scales to the true target before the flow.

## Risks of candidate 1

- Results change only for data with a region of positive value whose target is below 4 floors and whose area falls below the floor.
- With a target that cannot be reached, the tiny region can end further off than on main (see the stall rule below).
- Runs that could not reach a target ended `converged` before; now they can end `stalled` or `completed`, use more iterations, show large errors and produce more invalid regions.
- The documented meaning of `error_floor` changes (a region below the floor no longer counts as on target unless its value is 0).

Not verified: multiresolution runs, the quadtree validity method, the effect on Voronoi cells with `premorph`, `grid=1024`. A library change would also have to decide whether the errors of the unmorphed state (`workflow.py`) follow the same rule.

## Why the floor exists

| When | What | Reason given |
|---|---|---|
| Issue 35 / PR 35 | Both areas are floored at one grid cell before the log ratio | A value of 0 gave an infinite error for the whole run, and so did an area that collapsed to 0. The cell was chosen because the solver does not resolve a finer area difference |
| Issue 87 | The one-cell floor reported as a defect | Errors depended on the grid and small regions counted as on target (counties: 4.5 % reported, 58.5 % true). Its third suggestion, a floor only where the target is about 0, is rule (b) below |
| PR 121, report `error-floor` | Floor changed to `error_floor = 1e-3` times the mean target area | Independent of the grid. A hard floor was kept so that a region above it has its exact error and a collapsed or zero-valued region stays finite. States and districts were unchanged; on the counties the default was not sensitive |

So the floor has two stated purposes: finite errors for zero or collapsed areas, and, from PR 35, not asking for more accuracy than the solver has. PR 121 did not test data with targets far below the floor. That the floor is also the target of `component_scaling="flow"` for such a region is not mentioned in these sources.

**Is the floor high on the world data?** As a share of the total area it is `1e-3 / number of regions`. It is set by the number of regions and not by the values.

| Data | regions | floor, share of total area | smallest target / floor | targets below the floor / below 4 floors |
|---|---|---|---|---|
| US states | 49 | 2.0e-5 | 88 | 0 / 0 |
| Districts | 432 | 2.3e-6 | 701 | 0 / 0 |
| Counties (population) | 3108 | 3.2e-7 | 1.12 | 0 / 3 |
| World, population | 176 | 5.7e-6 | 0.078 | 2 / 3 |
| World, GDP | 176 | 5.7e-6 | 0.57 | 1 / 8 |

The world floor (about 850 km2 of land area) is higher than that of the US sets as a share, because there are fewer regions than in the districts or counties. The cause of the two failures is mostly the spread of the values: Antarctica's and the Falklands' targets are more than ten times below that floor.

## Two rules compared with main

- **Rule (a):** floor of a region with a positive value `min(error_floor * mean target, target / 4)`.
- **Rule (b):** no floor for a region with a positive value.
- Both: values of 0 keep the floor, and `component_scaling="flow"` gets the true target of a positive value. Same rule for the errors of the unmorphed state.

![Regions off and worst true error per case](rules.png)

"True" errors are linear, `|area / (value share x total output area) - 1|`, over the regions with a positive value. Reported errors are the library's.

**Results**

- **States, districts, every zero-value case of report `zero-value-handling-study` and PR 35:** both rules are identical to main (status, iterations, errors, invalid regions).
- **Targets far below the floor (world population, synthetic):** (a) and (b) are identical to each other.
- **Counties:** (a) is identical to main. (b) differs: at grid 512 better (822 instead of 1170 regions off, median 1.5 % instead of 4.6 %) with 144 instead of 35 invalid regions; at grid 256 about the same; in the ladder with "flow" better, without component scaling a worse true mean (215 % against 31 %). The difference at grid 512 comes from `recompute_on_rise`: an unfloored collapsing county raises the maximum error, which triggers more recomputations of the velocity field. With `recompute_on_rise=None`, (b) gives exactly main's result (checked at grid 512 without component scaling). It is therefore a side effect on the schedule and not a gain from measuring the error differently.
- **World GDP:** with "flow", (b) stalls at 490 iterations with 34 regions off, and main and (a) stall at 970 with 21. Without component scaling (b) is better: 12 regions off against 15.
- **Stall rule:** with a target that cannot be reached, both rules often stall where main converged, or run all iterations. Some end with the tiny region further off than on main, because main kept running toward the floor: large region at weight 1e-6, 2700x (stall at 430) against 1100x on main (converged at 943). Others stop later or end closer.
- **Tests (flow and Voronoi):** (a) 815 passed. (b) 814 passed, 1 failed: `test_the_floor_follows_the_option`, because under (b) `error_floor` affects only values of 0.
- Under (b) a region with a positive value whose area collapses to exactly 0 gets an infinite error again, the second case of issue 35. This follows from the code; none of the runs produced it.
- Run times do not differ beyond the iteration counts.

![Counties at grid 512](counties.png)

The counties set of report `error-floor` (total votes) is not bundled and was not found. These runs use the bundled 2020 census counties (contiguous, population, ESRI:102008, `area_scale=1e-6`), a substitute whose numbers are not comparable with that report.

## Revised recommendation

Rule (a). It is identical to main wherever no region with a positive value is both targeted below 4 floors and shrunk below the floor, which includes the states, districts, counties and all zero-value cases, and it fixes the reported failures. Rule (b) has the same effect on those failures, changes runs that have nothing to do with them (any area that falls below the floor), takes most of the meaning from `error_floor`, and brings back the infinite error for a collapsed area.

Rule (a) does not help, and can make the end state of the tiny region worse, when the target cannot be reached; that is the second limit above.

## All runs

`grid=256` and `n_iter=500` unless the case says otherwise (world 1500, counties 300, synthetic 1500). "off, flow" in the scaling column: both settings gave the same numbers. Two numba threads, one repeat; seconds include only the call.

| Case | scaling | rules | status, iterations | reported mean / max % | true mean / max % | off | invalid | seconds |
|---|---|---|---|---|---|---|---|---|
| states grid 128 | off | main, a, b | converged 62 | 1.31 / 9.66 | 1.3 / 8.87 | 0 | 0 | 2.5 |
| states grid 128 | flow | main, a, b | converged 62 | 1.34 / 9.76 | 1.33 / 8.92 | 0 | 0 | 1.7 |
| districts grid 128 | off | main, a, b | converged 118 | 1.84 / 9.68 | 1.83 / 9.77 | 0 | 23 | 0.5 |
| districts grid 128 | flow | main, a, b | converged 137 | 1.39 / 8.13 | 1.41 / 7.94 | 0 | 19 | 1.8 |
| states grid 256 | off | main, a, b | converged 112 | 0.204 / 0.789 | 0.203 / 0.783 | 0 | 0 | 0.5 |
| states grid 256 | flow | main, a, b | converged 112 | 0.206 / 0.787 | 0.204 / 0.769 | 0 | 0 | 0.7 |
| districts grid 256 | off | main, a, b | converged 145 | 1.42 / 9.76 | 1.42 / 9.76 | 0 | 12 | 0.7 |
| districts grid 256 | flow | main, a, b | converged 154 | 1.35 / 8.64 | 1.32 / 8 | 0 | 15 | 2.0 |
| states grid 512 | off | main, a, b | converged 214 | 0.666 / 9.23 | 0.682 / 9.22 | 0 | 0 | 0.8 |
| states grid 512 | flow | main, a, b | converged 214 | 0.659 / 9.13 | 0.674 / 9.13 | 0 | 0 | 1.4 |
| districts grid 512 | off | main, a, b | converged 264 | 0.39 / 6.75 | 0.386 / 6.72 | 0 | 18 | 1.0 |
| districts grid 512 | flow | main, a, b | converged 283 | 0.0597 / 9.33 | 0.0731 / 8.5 | 0 | 22 | 3.4 |
| 3x3 zero grid 64 | off, flow | main, a, b | converged 37 | 0.307 / 0.454 | 0.344 / 0.352 | 0 | 0 | 0.2 |
| 3x3 zero grid 128 | off, flow | main, a, b | converged 71 | 1.33 / 1.67 | 1.49 / 1.5 | 0 | 0 | 0.2 |
| 3x3 zero grid 256 | off, flow | main, a, b | converged 127 | 0.227 / 0.281 | 0.255 / 0.266 | 0 | 0 | 0.3 |
| 3x3 zero grid 512 | off, flow | main, a, b | converged 235 | 0.608 / 5.28 | 0.0392 / 0.0509 | 0 | 0 | 0.7 |
| 3x3 zero PR35 | off, flow | main, a, b | converged 37 | 0.307 / 0.454 | 0.344 / 0.352 | 0 | 0 | 0.0 |
| 3x3 zero n_iter 100 | off, flow | main, a, b | completed 100 | 47.8 / 3.16e+03 | 0.363 / 0.665 | 0 | 0 | 0.0 |
| Wyoming = 0 | off | main, a, b | converged 150 | 0.991 / 7.03 | 1.02 / 7 | 0 | 0 | 0.6 |
| Wyoming = 0 | flow | main, a, b | converged 155 | 0.7 / 5.01 | 0.609 / 2.78 | 0 | 0 | 0.8 |
| Texas = 0 | off | main, a, b | completed 500 | 4.31 / 203 | 1.98 / 8.14 | 0 | 2 | 0.5 |
| Texas = 0 | flow | main, a, b | completed 500 | 4.9 / 272 | 1.87 / 8.01 | 0 | 4 | 1.8 |
| Texas = 0, 2000 it, stall off | off | main, a, b | converged 1119 | 1.47 / 9.57 | 1.31 / 2.38 | 0 | 3 | 0.9 |
| Texas = 0, 2000 it, stall off | flow | main, a, b | converged 1105 | 4.37 / 7.79 | 1.46 / 10.6 | 1 | 9 | 4.2 |
| counties grid 256 | off | main, a, b | stalled 220 | 45.1 / 6.59e+03 | 51.9 / 3.84e+03 | 2050 | 69 | 2.2 |
| counties grid 256 | flow | main, a, b | stalled 220 | 45.1 / 6.89e+03 | 52.2 / 4e+03 | 2052 | 77 | 6.0 |
| counties grid 512 | off | main, a | completed 300 | 18.4 / 6.8e+03 | 23.3 / 1.95e+03 | 1170 | 35 | 2.6 |
| counties grid 512 | off | b | completed 300 | 13 / 2.17e+03 | 15.5 / 989 | 822 | 144 | 2.9 |
| counties grid 512 | flow | main, a | completed 300 | 18.2 / 6.8e+03 | 23 / 1.8e+03 | 1155 | 39 | 7.6 |
| counties grid 512 | flow | b | completed 300 | 13.4 / 1.72e+03 | 15.8 / 924 | 845 | 157 | 9.2 |
| counties grid 256, 1000 it, stall off | off | main, a | completed 1000 | 44.7 / 6.86e+03 | 49.8 / 2.24e+03 | 2012 | 117 | 4.7 |
| counties grid 256, 1000 it, stall off | off | b | completed 1000 | 44.7 / 6.78e+03 | 50.1 / 2.38e+03 | 2001 | 103 | 4.8 |
| counties grid 256, 1000 it, stall off | flow | main, a, b | completed 1000 | 44.8 / 6.95e+03 | 51 / 2.51e+03 | 2003 | 117 | 17.8 |
| counties ladder 128 to 512 | off | main, a | stalled 210 | 15.9 / 1.8e4 | 30.9 / 1.8e4 | 884 | 491 | 4.5 |
| counties ladder 128 to 512 | off | b | stalled 320 | 13.3 / 6.1e5 | 215 / 6.1e5 | 701 | 528 | 5.7 |
| counties ladder 128 to 512 | flow | main, a | stalled 170 | 15.6 / 4.5e5 | 166 / 4.5e5 | 870 | 535 | 16.7 |
| counties ladder 128 to 512 | flow | b | stalled 250 | 13.1 / 3.6e+03 | 17.8 / 3.59e+03 | 765 | 412 | 19.8 |
| world population sphere | off | main | completed 1500 | 1.74 / 86.7 | 14.2 / 2.02e+03 | 3 | 5 | 6.9 |
| world population sphere | off | a, b | stalled 1300 | 4.19 / 1.77e+03 | 15 / 2.08e+03 | 4 | 5 | 6.8 |
| world population sphere | flow | main | converged 420 | 1.14 / 9.99 | 12.8 / 1.18e+03 | 2 | 3 | 6.8 |
| world population sphere | flow | a, b | converged 288 | 1.16 / 9.85 | 1.16 / 8.73 | 0 | 1 | 7.0 |
| world population EPSG:8857 | off | main | stalled 730 | 6.83 / 6.43e+03 | 376 / 6.3e4 | 16 | 5 | 0.6 |
| world population EPSG:8857 | off | a, b | stalled 470 | 10.6 / 9.7e4 | 576 / 9.7e4 | 16 | 1 | 0.5 |
| world population EPSG:8857 | flow | main | converged 436 | 1.06 / 9.95 | 13.1 / 1.2e+03 | 2 | 2 | 3.6 |
| world population EPSG:8857 | flow | a, b | converged 445 | 2.32 / 9.59 | 2.27 / 9.47 | 0 | 3 | 3.6 |
| world population sphere dt 0.18 | off | main | completed 1500 | 1.82 / 50.7 | 13.6 / 1.92e+03 | 3 | 6 | 2.3 |
| world population sphere dt 0.18 | off | a, b | completed 1500 | 3.76 / 1.36e+03 | 13.6 / 1.92e+03 | 3 | 6 | 2.3 |
| world population sphere dt 0.18 | flow | main | converged 265 | 2.01 / 9.31 | 12.9 / 1.16e+03 | 2 | 2 | 4.0 |
| world population sphere dt 0.18 | flow | a, b | converged 307 | 0.31 / 9.49 | 0.317 / 8.63 | 0 | 1 | 4.7 |
| world population sphere dt 0.22 | off | main | completed 1500 | 2.55 / 66.1 | 13.5 / 1.74e+03 | 3 | 7 | 2.3 |
| world population sphere dt 0.22 | off | a, b | stalled 1150 | 4.09 / 2.07e+03 | 16.1 / 2.27e+03 | 4 | 4 | 1.8 |
| world population sphere dt 0.22 | flow | main | converged 236 | 1.32 / 9.99 | 13.5 / 1.22e+03 | 2 | 4 | 3.4 |
| world population sphere dt 0.22 | flow | a, b | converged 273 | 0.511 / 9.8 | 0.509 / 8.98 | 0 | 4 | 4.7 |
| world GDP sphere | off | main | stalled 1120 | 4.04 / 268 | 4.94 / 177 | 15 | 17 | 2.1 |
| world GDP sphere | off | a | stalled 1120 | 4.14 / 300 | 4.94 / 177 | 15 | 17 | 1.8 |
| world GDP sphere | off | b | completed 1500 | 3.5 / 143 | 4.65 / 200 | 12 | 17 | 2.8 |
| world GDP sphere | flow | main | stalled 970 | 5.06 / 107 | 29 / 3.92e+03 | 21 | 18 | 11.4 |
| world GDP sphere | flow | a | stalled 970 | 4.22 / 300 | 6.43 / 329 | 21 | 17 | 12.8 |
| world GDP sphere | flow | b | stalled 490 | 7.77 / 332 | 9.55 / 332 | 34 | 9 | 7.9 |
| world, Antarctica and Falklands = 1 | off | main | completed 1500 | 2.11 / 61.7 | 5.2e4 / 8.3e6 | 3 | 6 | 2.3 |
| world, Antarctica and Falklands = 1 | off | a, b | stalled 460 | 15 / 2.9e7 | 1.9e5 / 3.0e7 | 4 | 2 | 0.8 |
| world, Antarctica and Falklands = 1 | flow | main | converged 420 | 1.14 / 9.99 | 4.9e4 / 4.4e6 | 2 | 3 | 5.2 |
| world, Antarctica and Falklands = 1 | flow | a, b | converged 319 | 0.684 / 9.86 | 0.719 / 9.57 | 0 | 1 | 5.3 |
| world, four countries = 100 | off | main | completed 1500 | 2.23 / 89.6 | 741 / 8.1e4 | 8 | 11 | 2.4 |
| world, four countries = 100 | off | a, b | stalled 900 | 19 / 1.4e5 | 1.44e+03 / 1.4e5 | 7 | 9 | 1.6 |
| world, four countries = 100 | flow | main | completed 1500 | 0.731 / 37.2 | 918 / 6.2e4 | 7 | 12 | 16.4 |
| world, four countries = 100 | flow | a, b | completed 1500 | 6.98 / 5.2e4 | 362 / 5.2e4 | 4 | 11 | 18.0 |
| world, four countries = 0 | off | main | completed 1500 | 2.28 / 85.5 | 2.8 / 187 | 3 | 14 | 2.4 |
| world, four countries = 0 | off | a, b | completed 1500 | 2.9 / 187 | 2.8 / 187 | 3 | 14 | 3.1 |
| world, four countries = 0 | flow | main | converged 416 | 0.309 / 10 | 7.11 / 1.18e+03 | 1 | 5 | 9.7 |
| world, four countries = 0 | flow | a, b | completed 1500 | 1.61 / 38.9 | 1.48 / 8.99 | 0 | 8 | 18.9 |
| center 0.0001 | off, flow | main | converged 53 | 0.572 / 4.82 | 13.3 / 812 | 1 | 0 | 0.5 |
| center 0.0001 | off, flow | a, b | converged 87 | 1.17 / 8.76 | 1.19 / 8.56 | 0 | 0 | 0.5 |
| center 1e-06 | off, flow | main | converged 53 | 0.549 / 4.62 | 1.42e+03 / 9.1e4 | 1 | 0 | 0.0 |
| center 1e-06 | off, flow | a, b | stalled 120 | 6.45 / 5.12e+03 | 80 / 5.12e+03 | 1 | 0 | 0.1 |
| center 1e-09 | off, flow | main | converged 53 | 0.549 / 4.62 | 1.4e6 / 9.1e7 | 1 | 0 | 0.0 |
| center 1e-09 | off, flow | a, b | stalled 110 | 18.6 / 5.2e6 | 8.1e4 / 5.2e6 | 1 | 0 | 0.1 |
| corner 0.0001 | off, flow | main | converged 58 | 0.0985 / 1.4 | 11.3 / 718 | 1 | 0 | 0.0 |
| corner 0.0001 | off, flow | a, b | converged 374 | 1.22 / 9.72 | 1.23 / 9.7 | 0 | 0 | 0.2 |
| corner 1e-06 | off, flow | main | converged 58 | 0.0964 / 1.38 | 1.28e+03 / 8.2e4 | 1 | 0 | 0.0 |
| corner 1e-06 | off, flow | a, b | stalled 770 | 5.89 / 3.43e+03 | 53.7 / 3.42e+03 | 1 | 0 | 0.3 |
| corner 1e-09 | off, flow | main | converged 58 | 0.0964 / 1.38 | 1.3e6 / 8.2e7 | 1 | 0 | 0.1 |
| corner 1e-09 | off, flow | a, b | stalled 290 | 19.5 / 8.2e6 | 1.3e5 / 8.2e6 | 1 | 0 | 0.1 |
| large 0.0001 | off, flow | main | converged 987 | 0.465 / 9.55 | 20.2 / 974 | 1 | 0 | 0.4 |
| large 0.0001 | off, flow | a, b | stalled 1240 | 5.45 / 1.17e+03 | 23.9 / 1.17e+03 | 1 | 0 | 0.4 |
| large 1e-06 | off, flow | main | converged 943 | 1.68 / 9.94 | 2.16e+03 / 1.1e5 | 1 | 0 | 0.4 |
| large 1e-06 | off, flow | a, b | stalled 430 | 17.7 / 2.7e5 | 5.6e+03 / 2.7e5 | 1 | 0 | 0.2 |
| large 1e-09 | off, flow | main | converged 943 | 1.69 / 9.9 | 2.2e6 / 1.1e8 | 1 | 0 | 0.3 |
| large 1e-09 | off, flow | a, b | stalled 280 | 36.3 / 3.6e8 | 7.4e6 / 3.6e8 | 1 | 0 | 0.1 |
| island 0.0001 | off | main | converged 831 | 4.41 / 9.95 | 19.3 / 984 | 1 | 1 | 0.7 |
| island 0.0001 | off | a, b | stalled 320 | 4.91 / 1.87e+03 | 29 / 1.87e+03 | 1 | 1 | 0.5 |
| island 0.0001 | flow | main | converged 109 | 0.138 / 0.15 | 12.7 / 829 | 1 | 0 | 0.1 |
| island 0.0001 | flow | a, b | converged 116 | 0.43 / 9.22 | 0.147 / 9.55 | 0 | 0 | 0.1 |
| island 1e-06 | off | main | converged 777 | 2.22 / 9.92 | 1.66e+03 / 1.1e5 | 1 | 1 | 0.3 |
| island 1e-06 | off | a, b | stalled 190 | 13 / 2.5e5 | 3.82e+03 / 2.5e5 | 1 | 1 | 0.1 |
| island 1e-06 | flow | main | converged 109 | 0.136 / 0.148 | 1.42e+03 / 9.3e4 | 1 | 0 | 0.1 |
| island 1e-06 | flow | a, b | converged 133 | 0.263 / 9.93 | 0.153 / 9.8 | 0 | 0 | 0.1 |
| island 1e-09 | off | main | converged 776 | 1.2 / 9.99 | 1.7e6 / 1.1e8 | 1 | 1 | 0.3 |
| island 1e-09 | off | a, b | stalled 160 | 25.7 / 2.6e8 | 4.1e6 / 2.6e8 | 1 | 1 | 0.1 |
| island 1e-09 | flow | main | converged 109 | 0.138 / 0.15 | 1.4e6 / 9.3e7 | 1 | 0 | 0.1 |
| island 1e-09 | flow | a, b | converged 148 | 0.211 / 1.2 | 0.0218 / 1.4 | 0 | 0 | 0.1 |
| eight tiny 0.0001 | off, flow | main | converged 152 | 1.74 / 9.99 | 58.1 / 863 | 8 | 0 | 0.1 |
| eight tiny 0.0001 | off, flow | a, b | completed 1500 | 8.87 / 222 | 11.9 / 222 | 8 | 2 | 0.5 |
| eight tiny 1e-06 | off, flow | main | converged 166 | 3.12 / 9.26 | 6.54e+03 / 9.6e4 | 8 | 0 | 0.1 |
| eight tiny 1e-06 | off, flow | a, b | stalled 390 | 110 / 8.3e4 | 5.22e+03 / 8.3e4 | 8 | 0 | 0.1 |

## Seen on the way (not caused by the floor, not investigated)

- Sphere, GDP column, `component_scaling="flow"`, `stall_patience=None` with `n_iter` of 2500 or more (3000, and 2500 with `error_floor=0`): `ValueError: a hole of region ... has come to enclose both poles`, on main as well as with the candidate.
- EPSG:8857, population, `component_scaling="prescale"`: stalls with 168 regions off, Taiwan 43 times its target, on main and on the candidate.
