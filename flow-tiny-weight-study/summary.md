---
title: Flow cartogram - why a region of tiny weight stops short of its target
description: The error floor (error_floor, 1e-3 of the mean target area) caps both the stopping test and component_scaling="flow"; a candidate that uses the true target of a region with a positive value brings Antarctica and the Falklands on target.
kind: study
url: https://github.com/bright-fakl/carto-flow/issues/361
topic: flow
project: carto-flow
date: 2026-12-22
before: regions.png
after: regions.png
inputs: bundled world data (176 regions, population; GDP as a second column), sphere and EPSG:8857; synthetic square coverages with one or more tiny weights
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

- Results change only for data with a region of positive value whose target is below 4 floors.
- Runs that could not reach a target ended `converged` before; now they can end `stalled` or `completed`, use more iterations, show large errors and produce more invalid regions.
- The documented meaning of `error_floor` changes (a region below the floor no longer counts as on target unless its value is 0).

Not verified: multiresolution runs, the quadtree validity method, the effect on Voronoi cells with `premorph`, `grid=1024`. A library change would also have to decide whether the errors of the unmorphed state (`workflow.py`) follow the same rule.

## Seen on the way (not caused by the floor, not investigated)

- Sphere, GDP column, `component_scaling="flow"`, `stall_patience=None` with `n_iter` of 2500 or more (3000, and 2500 with `error_floor=0`): `ValueError: a hole of region ... has come to enclose both poles`, on main as well as with the candidate.
- EPSG:8857, population, `component_scaling="prescale"`: stalls with 168 regions off, Taiwan 43 times its target, on main and on the candidate.
