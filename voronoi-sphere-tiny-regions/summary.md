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

## Not covered

- `F` is not evaluated; acceptance uses the gradient sign. The two are equivalent for a concave function, but the value was not compared along a step.
- Run time of hard inputs grew (the loaded-machine time above); about half of each evaluation is the polygon intersection with the land, which could use tiles as the flat solver does.
- Results are sensitive to small changes of the fit (the number of evaluations of the 177-country solve varied between 120 and 340 with the growth factor of the bracket); all variants converged.
- No points or non-Natural-Earth data; no other resolutions of `SphereBackend`.

🤖 Generated with [Claude Code](https://claude.com/claude-code)
