---
title: Voronoi on the sphere - tiny regions reach their areas
description: The exact area solve on the sphere as an ascent on the concave dual of optimal transport, with one-cell fits for cells whose area follows its offset over a tiny range.
kind: pr
pr: 382
url: https://github.com/bright-fakl/carto-flow/pull/382
topic: voronoi-sphere
project: carto-flow
branch: fix/voronoi-sphere-tiny-regions
base: main
date: 2026-12-21
before: world_before_after.png
after: world_before_after.png
inputs: Natural Earth countries with a population (177), with and without premorph, and subsets
---

Fixes #376.

## Result

177 countries, `premorph=True`: 21 cells more than 10 % off (mean 178 %, max 23 282 %) before, none after (mean 0.004 %, max 0.22 %). Without premorph: 7 cells more than 10 % off (max 554 %) before, none after (max 0.15 %). Figure: `world_before_after.png` (input outline, before, after; the cells that were off, with ratios), `error_by_target.png` (area error of every cell against its target, premorph alone, the solve from the morph centers, the pipeline with and without premorph).

```python
world = load_world(); world = world[world.pop_est > 0].reset_index(drop=True)
result = create_voronoi_cartogram(world, weights="pop_est", projection="sphere", premorph=True)
```

## Derivation: does the dual of the flat solve carry over?

Yes, with one exception that is the limit of the method.

The cell of generator `i` is `{x : f_i (g_i . x) >= f_j (g_j . x) for all j}`. With `w_i = log f_i`, and where `g_i . x > 0`, this is `w_i + log(g_i . x) >= w_j + log(g_j . x)`, which is `argmin_i [c(x, g_i) - w_i]` for the cost `c(x, g) = -log(g . x)` (infinite where `g . x <= 0`). The partition is the c-cell partition of semi-discrete optimal transport from the land to the generators, and `w` is the Kantorovich potential. The dual function is

    F(w) = sum_i w_i t_i + integral over the land of min_i( c(x, g_i) - w_i ) dx.

- **Gradient.** For fixed `x` the integrand is a minimum of functions affine in `w`, so `F` is concave, and by Danskin's theorem `dF/dw_i = t_i - A_i` (target minus the area of cell `i`; ties have measure 0). Checked: for the points that stand for the land the central difference of `F` equals `t - A` to 1e-5 (test), and the sample areas approach the polygon areas as the grid is refined.
- **Hessian.** `-d2F/dw_i dw_j = dA_i/dw_j = -ell_ij / |grad(log cos_i - log cos_j)|` on the shared boundary (`ell` the boundary length on the land), diagonal the negated row sum. This is the matrix that `_cells` already builds for the Newton step. Checked on the 177 countries: symmetric to 1e-13, zero row sums to 1e-15, no eigenvalue below -1e-16 (the null space is `w -> w + constant` and, for cells with no boundary on land, one vector each), entries equal to central differences of the exact polygon areas (`dual_checks.png`, right). Concavity along 12 random directions: 84 of 84 second differences are non-positive.
- **Where it breaks.** Where `g . x <= 0` for all but one generator the cost is finite for that one only, so the integrand is `-log cos_i - w_i` for any `w`: the area of cell `i` never falls below that land (the "land one generator reaches" of #355). If its target is smaller, `dF/dw_i = t_i - A_i < 0` for every `w_i`, `F` increases without bound as `w_i -> -infinity` and has no maximum: the primal (transport with this cost) is infeasible. Where `g . x <= 0` for all generators, no cost is finite; the code gives the place to the generator with the largest `f cos` (all negative), which is not a c-cell rule, so the area vector there is not a gradient. This needs land in the open hemisphere opposite to every generator and did not occur in any input tried.
- **What carries over from the flat solve.** Concave dual, gradient = area deficit, Hessian = weighted Laplacian, Levenberg-Marquardt damping with an adaptive factor, revival of cells without land. What does not: the value of `F` (the flat code integrates `|x - p|^2` over polygons in closed form; `integral of log(g . x)` over a spherical polygon clipped to coastlines has none), so a step is accepted when the gradient at its end still has a positive component along it. By concavity `F(w + s) - F(w) >= (dF/dw at w + s) . s >= 0` then, so `F` rises (an Armijo condition is not enforced). Exact revival of a cell to the level at which it holds land is replaced by a one-cell fit (see below) because the level is a minimum of a ratio of linear forms over the land, and the fit finds the target directly.

## Why the old solve failed on tiny cells

Traced on the 177 countries with premorph (state at the start of the exact solve):

- **Flat, then a cliff.** `dw_sweep` (`dual_checks.png`, left): the area of the French Southern and Antarctic Lands cell stays at 236 times its target while `w` of the cell falls by 0.2 or rises by 1e-4, because the cell holds its whole island; the derivative is exactly 0, so Newton's method cannot move it. The windows in which the areas of tiny cells equal their targets are 1e-5 to 1e-4 wide in `w`, against steps of 1e-2 to 1e-1 for the other cells.
- **Acceptance.** The old accept test `sum((s - t)^2 / t)` is dominated by the 100 cells far from their targets; a step that moves a tiny cell through its window and the others a little is not accepted, up to 11 of 12 halvings are used, and the stall rule ends the solve after 8 iterations having lowered the residual by 4 % (French Southern and Antarctic Lands 236 -> 231 times, Falkland Islands 0.14 -> 8.6 times: it passes through its target between iterations).
- **Sample resolution is not the cause.** The final solve measures exact polygons. The grid that measures areas during the relaxation (400 rows: one point is 1.1e-5 of the land) cannot see targets below that: four targets are smaller, and 4000 rows (9 million points) still miss the smallest (1.8e-8). So only the exact solve can reach these cells, and the relaxation's `area_cv` is blind to them.
- **Premorph and solve are separate contributions.** Area error of each cell by target size (mean, max in %), 177 countries:

| target share | n | morph alone | solve from the morph centers, before | after | solve from the original centers (no premorph, no relaxation), before | after |
|---|---|---|---|---|---|---|
| < 1e-6 | 3 | 10 592, 22 911 | 34 027, 71 464 | 0.0, 0.1 | 6 022 673, 11 259 607 | 0.1, 0.4 |
| 1e-6 to 1e-5 | 1 | 134 | 46 | 0.9 | 293 710 | 0.0 |
| 1e-5 to 1e-4 | 13 | 2.5, 8.1 | 727, 2 585 | 0.2, 0.6 | 4 617, 25 397 | 0.0, 0.1 |
| 1e-4 to 1e-3 | 58 | 1.7, 10.8 | 103, 2 083 | 0.0, 0.4 | 612, 5 201 | 0.0, 0.0 |
| >= 1e-3 | 102 | 2.6, 9.7 | 21, 203 | 0.0, 0.1 | 103, 1 120 | 0.0, 0.0 |

The flow morph leaves the three smallest regions 100 to 230 times too large (#361; its grid cannot resolve them), but this does not matter to the new solve, which reaches every target from the centers of the original regions. The old solve fails at every size when started from unrelaxed centers; with premorph and relaxation it reaches most cells (`error_by_target.png`, c) and misses the tiny ones. So premorph is not what reaches the tiny targets and is not needed for them; the findings here do not say whether it is still wanted for the shape and place of the cells (the flow morph has already moved the area).

## What changed in the code

`_solve_exact` (`sphere.py`):

```python
step = solve(jacobian + damping * typical * I, residual - mean)      # Levenberg-Marquardt
trial = clip(w + clip(step, +-1), +-8)
cells, share, jacobian = evaluate(trial)
if empty cells: trial = fit(trial, empty)                            # exact one-cell fits
if (target - share) @ (trial - w) >= 0: accept  else: damping *= 10  # F rises along the step
...
off = cells off target whose area the step changed by >= 10 % or that have no derivative
w = fit(w, off)                                                      # maximum of F along each offset
```

`fit` solves `area_i(w_i) = target_i` for one offset by bracketing (Newton step from the derivative, then doubling) and interpolation of the log of the area, on `_cells(..., which=[i])` (about 1 ms per evaluation). `_cells` gets an optional `which`. The solve keeps the best iterate by mean error, stops on the same stall rule (now on the mean error), and a cell stays within 8 of the mean of `w`.

## Other inputs

Mean / max error in %, and time (a loaded machine, other agents running), before -> after:

| input | before | after |
|---|---|---|
| 177 countries, premorph | 178 / 23 282 (20 s) | 0.004 / 0.22 (47 to 75 s) |
| 177 countries, no premorph | 5.3 / 554 (285 s) | 0.001 / 0.11 (38 s) |
| 177 countries, projected (EPSG:8857), premorph | 180 / 22 637 (15 s) | 0.001 / 0.07 (43 s) |
| 177 countries, boundary="bbox", premorph / not | 0.05 / 0.2 (23 s) | 0.001 / 0.06 (21 s) |
| 176 without Antarctica, premorph / not | 2.8 / 409 (56 s); 1.9 / 251 (22 s) | 0.002 / 0.24 (50 s); 0.001 / 0.05 (34 s) |
| Europe 39, premorph / not | 0.02 / 0.18 (2.4 s); 0.06 / 0.15 (1.8 s) | 0.003 / 0.08 (2.3 s); 0.002 / 0.01 (2.1 s) |
| Africa 51, no premorph | 0.03 / 0.21 (3.7 s) | 0.02 / 0.19 (2.9 s) |
| Asia 47, N. America 18, S. America 13, Oceania 7, US states 51 (premorph) | max 0.19 to 0.24, 0.9 to 4.7 s | max 0.02 to 0.19, 0.9 to 4.5 s |
| 6 continents, premorph | 0.12 / 0.20 | 0.03 / 0.11 |
| 6 continents, no premorph | 118 / 666 (2.5 s) | 118 / 666 (1.9 s), unchanged: land that only one generator reaches |
| 12 most populous countries, `boundary="union"` | 7.9 / 16.6, not converged | 0.04 / 0.15, converged (22 % of the land changes hands across the water; the warning stays) |

South America with Antarctica and the French Southern and Antarctic Lands (15 regions, premorph, resolution 200) is the regression test: before, French Southern and Antarctic Lands 36 times its target, Falkland Islands 9.9 times, Antarctica 3.5 times; after, all within 0.2 %.

## Shared code with the flat solve

`voronoi_cartogram/_dual.py` holds what both solves use: `damped_solve` (the damped step) and `ascend` (the ascent loop, including the acceptance test). `ClippedPowerDiagram._solve` and `_solve_exact` pass in the geometry: the direction (flat: sparse Laplacian of the edges; sphere: dense jacobian of the cells), the trial point (sphere: clipped, empty cells refitted), `after` (flat: revival of empty cells; sphere: one-cell fits of nonlinear cells), and the areas of a state.

```python
def ascend(w, state, *, iterations, direction, trial, target, areas, done, after, tries=10, halvings=0):
    damping = 1e-6
    for _ in range(iterations):
        if done(w, state): return w, state, True
        for _ in range(tries):                       # raise the damping until some step is accepted
            step = direction(state, damping)
            for t in (1, 1/2, ..., 1/2**halvings):   # flat: 3 halvings; sphere: none
                w_new, state_new = trial(w, step, t)
                if (target - areas(state_new)) @ (w_new - w) >= 0:   # the gradient still points along the step
                    break
            else:
                damping *= 10; continue
            break
        else:
            break
        w, state = after(w, state, w_new, state_new)
        damping = damping * 0.3 if t == 1 else damping
    return w, state, done(w, state)
```

Shared versions tried on the flat solve, compared with main (flat inputs: Europe, world by population, world by GDP, United States with Alaska and Hawaii, 40 random outlines of separate parts with weights over 4 orders of magnitude, 320 revivals of empty cells among them). Mean / max area error in %, time of the solve (machine loaded by other work, times vary by about 30 %):

| variant | Europe | world, pop | world, GDP | US, AK, HI | 40 outlines (converged, mean / max error %, diagrams, time) |
| --- | --- | --- | --- | --- | --- |
| main (value of F, Armijo) | 0.018 / 0.58, 0.4 s | 0.013 / 0.99, 7.3 s | 0.0009 / 0.047, 7.2 s | 0.015 / 0.34, 2.9 s | 40/40, 0.006 / 0.59, 2223, 9.5 s |
| one acceptance rule, gradient along the step, 3 halvings (kept) | 0.006 / 0.071, 0.3 s | 0.0001 / 0.017, 5.7 s | 0.0035 / 0.617, 6.4 s | 0.005 / 0.222, 2.4 s | 40/40, 0.011 / 0.95, 2269, 9.3 s |
| same, no halving | 0.036 / 0.33, 0.4 s | 0.004 / 0.67, 8.8 s | 0.0013 / 0.23, 6.4 s | 0.057 / 0.49, 2.4 s | 40/40, 0.010 / 0.91, 1981, 10.6 s |
| one-cell fits (shared `fit_cell`) for revival | 0.006 / 0.069, 0.3 s | 0.0003 / 0.046, 9.0 s | 0.0044 / 0.781, 12.6 s | 0.024 / 0.239, 2.1 s | 40/40, 0.006 / 0.98, 2203, 14.0 s |

- Acceptance: one rule in both solves, the gradient along the step. Every flat input still converges, every error is within `area_error_tol`; the max errors are lower on three of the four named inputs and higher for GDP, and on the random outlines (0.95 % against 0.59 %) (max 0.62 % against 0.05 %, still below the tolerance of 1 %), the number of diagrams is 2 % higher on the random outlines, and the solve is as fast or faster because the value of `F` (an extra pass over the cells) is no longer computed. The rule is common code now. The value test cannot be run on the sphere (no closed form), so the gradient test is the common one.
- Halving: the flat solve keeps 3 halvings of a step (`halvings=3`), the sphere none (a rejected step there raises the damping, which needed 52 instead of 181 global evaluations). One parameter, not shared as a value: without halving the flat errors are higher (Europe 0.33 against 0.07, US 0.49 against 0.22).
- One-cell fits for the revival of empty cells: converged on all inputs with similar errors, but 1.5 to 2 times slower (every evaluation builds the hull of the diagram; the revival of main evaluates all empty cells in one pass). Not shared. `_fit_cell` stays in `sphere.py`.
- Weight and step bounds (`_W_LIMIT`, step limit): they bound `w = log f`, so that `exp(w)` stays finite and the dual, which is unbounded for land that a single generator reaches, has a maximum. The flat offsets are squared lengths of the outline; a bound at a multiple of the outline scale never acts on these inputs, so it would be code without effect. Not shared.
- Sphere results are identical (cells as WKB) to the version before this change.

## Run time

Where the time goes (177 countries with premorph; one process, `NUMBA_NUM_THREADS=2`, machine loaded by other work). `_cells` is the evaluation of all cells (global) or of one cell (single); `_owners` is the sample dual of the premorph iterations.

| phase | before the box clip | after |
| --- | --- | --- |
| total | 41.7 s | 28 to 31 s |
| exact solve (two calls) | 34.8 s | 24 s |
| global evaluations | 126 calls, 24.2 s (0.19 s each) | 126 calls, 16.0 s (0.13 s each) |
| single-cell evaluations | 6221 calls, 7.6 s | 6221 calls, 5.5 s |
| `_owners` (630 calls, unchanged from main) | 4.4 s | 4.5 s |

First solve: 77 global evaluations in 26 iterations, 5003 single (13 to 16 s). Refinement on the ellipsoid areas: 49 global, 1218 single (8 s). Inside one global evaluation (0.11 s): intersection 20 % (after the clip of the land to the box of the cell; 43 % before), `union_all` of the triangles 15 %, `contains_xy` for the jacobian 7 %, the rest Python and the clipping kernel.

Tried and not kept:

- Threads over the cells (`ThreadPoolExecutor(2)`, shapely releases the GIL): 102 ms to 85 ms per global evaluation, 1.2 times; not worth the code and the race on the jacobian.
- Intersection per triangle piece, without the union: faster, but areas change by 5e-7 relative and the trajectory with them.
- Fitting every off cell after a step, not only the nonlinear ones: 69 + 43 global evaluations instead of 77 + 49, but 8000 instead of 5000 single evaluations; total 28.5 against 30.9 s under the same load, within the noise. Not kept.
- Skipping the refinement: the unrefined result has a max error of 0.5 to 1.2 % on the ellipsoid measure (the world 1.24 %, above the tolerance), so it is needed.
- Larger first step for plateau cells: x4 growth of the bracket gave 341 global evaluations instead of 126 (chaotic); not kept.
- `_owners` (numba argmax over all generators for each sample) is unchanged from main: 7 ms per call, 4.5 s of 30; an exact speed-up would need a spatial index over the offset weights; not done.

Cost of `test_premorph_weights_prescaling_and_auto`: 13 s on main, 54 s before; now 3 to 5 s. The test checks that weights, prescaling, zero weights and `projection="auto"` choosing the sphere work; the auto call now uses the 7 continents (global extent, equal weights) instead of the 177 countries. The 177-country solve is not run in any test; tiny targets are covered by `test_premorph_reaches_the_targets_of_tiny_regions` (8.9 s) and `test_solve_reaches_targets_far_below_the_area_of_a_cell` (a few ms).

Durations of the tests this PR adds or changes (`--durations`): tiny regions 8.9 s; premorph/prescaling/auto 3.2 s; the gradient, Laplacian, fit and group-warning tests under 0.5 s each; `test_land_that_must_change_hands...` 2.6 s. The module fixture `world` of `test_world` takes 16 s (14 s on main; its error falls from 0.17 % to 0.015 % max).

## Robustness of the tiny-cell fit

CI (Python 3.12) ended the 15-region case (South America, Antarctica, Southern Lands) with mean error 4.6 %, max 10.2 % and the warning about groups; the other Python versions converged. The premorph flow does not converge in 400 iterations there, so its regions, and with them the generators, differ slightly between platforms. Perturbing the generators of the local run by 1e-12 to 1e-6 (30 draws): 6 ended with one cell (target 1e-5) 9.3 % over its target; none of 30 after the change (worst 0.92 %). Cause: only cells whose area was nonlinear in the step were fitted one by one; a tiny cell has a small derivative, so the damped step (scaled by the median diagonal) barely moves it and it was never fitted. Fitting every off cell: 112 global and 9472 single evaluations on the 177 countries (126 and 6221 before), 34 s against 31 s on a loaded machine.

## Not covered

- `F` is not evaluated; acceptance uses the gradient sign. The two are equivalent for a concave function, but the value was not compared along a step.
- Run time of hard inputs grew (the loaded-machine time above); about half of each evaluation is the polygon intersection with the land, which could use tiles as the flat solver does.
- Results are sensitive to small changes of the fit (the number of evaluations of the 177-country solve varied between 120 and 340 with the growth factor of the bracket); all variants converged.
- No points or non-Natural-Earth data; no other resolutions of `SphereBackend`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
