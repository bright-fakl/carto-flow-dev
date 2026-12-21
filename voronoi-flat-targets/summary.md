---
title: Weighted Voronoi cartograms on an outline of separate parts
description: The offset solve stalled on outlines of several landmasses; it now maximizes the concave dual function and converges.
kind: pr
pr: 375
url: https://github.com/bright-fakl/carto-flow/pull/375
topic: voronoi-flat
project: carto-flow
branch: fix/voronoi-flat-targets
base: main
date: 2026-12-21
before: fig_before_after.png
after: fig_before_after.png
inputs: world countries, Europe, US states with Alaska and Hawaii
---



## What was wrong

A weighted Voronoi cartogram with the default `boundary="union"` and an outline of several landmasses missed its areas: for the world's countries 31 of 175 cells collapsed (median error 100 %), while `boundary="bbox"` converged. The same happened for Europe (median 5 %, max 508 %) and for the United States with Alaska and Hawaii (median 17 %, max 3560 %), and `premorph=True` did not fix it for the world (median 17 %). A finer raster did not help because the final cells are not read from the raster: `ClippedPowerDiagram.fit` solves the power offsets on the exact clipped cell areas, and that solve stalled.

The solve was a damped Newton iteration whose steps were accepted only if no cell fell below half of the smallest current or target area and the absolute residual norm fell. On an outline of separate parts the Hessian has near-null directions (cells linked by a very short edge in the land, or by none), so the Newton step is of the size of the whole map. Nearly every trial step empties dozens of cells and is rejected, the step is cut to a fraction of a percent, and the iteration ends with `accepted is None`. It is not a limit of the method: for fixed generators and positive targets the offsets exist for any outline, and the problem is the maximization of a concave function. Random outlines (one large and several small disks, generators uniform on the land, weights over four orders of magnitude) fail 39 of 40 times on main, and converge on a convex outline.

## What changed

`ClippedPowerDiagram.fit` maximizes the concave dual function `F(lambda) = sum_i lambda_i (t_i - A_i) + sum_i integral over cell i of |x - p_i|^2` (gradient `t_i - A_i`; the second moments come from the same clipping pass as the areas). The direction is the Newton direction with a Levenberg-Marquardt damping that adapts (it is also what gives a cell without an edge in the land a bounded step), a step is accepted if it increases `F` (Armijo), and a cell without area is raised to the lowest offset at which it holds land (computed exactly from the vertices of the clipped cells, because the level function is piecewise linear), by the largest fraction of the gap that keeps its area below its target. The special-casing of the old solve (isolated-cell step scales, restart from the least non-empty offsets, area floor) is gone. Docstring of the module describes the method.

## Verified

Same inputs, main versus this branch (median / max area error in percent, empty cells, seconds; weights `pop_est` unless noted). 

| Case | main | branch |
|---|---|---|
| world, default | 31 empty, 100 / 9.2e5, 6.8 s | 0 empty, 9.7e-9 / 0.14, 11 s |
| world, `RasterBackend(resolution=1200)` | 24 empty, 100 / 1.0e6, 8 s | 0 empty, 9.1e-9 / 0.004, 13.5 s |
| world, `premorph=True` | 0 empty, 16.8 / 2.6e4, 6.5 s | 0 empty, 3.2e-4 / 0.26, 8 s |
| world, `gdp_md_est` | 9 empty, 66 / 2.9e4, 20 s | 0 empty, 6.6e-7 / 0.31, 7.7 s |
| world, `AdhesiveBoundary` | 55 empty, 100 / 2.3e5, 17 s | 0 empty, 3e-5 / 0.79, 10.6 s |
| Europe, default | 5.4 / 508, 2.6 s | 2.7e-5 / 0.58, 0.4 s |
| Europe, `premorph=True` | 1.6 / 76, 0.3 s | 1.6e-5 / 0.49, 0.4 s |
| US with Alaska and Hawaii | 17.4 / 3560, 6.7 s | 2.6e-4 / 0.014, 11 s |
| US with Alaska and Hawaii, `premorph=True` | 0.034 / 9.7, 5.7 s | 2e-3 / 0.06, 3 s |

Results that converged before stay within `area_error_tol`, not always closer to the target (the solve stops as soon as every cell is within the tolerance): world `bbox` max 0.17 -> 0.71 %, `convex_hull` 0.13 -> 0.13 %, `circle` 0.03 -> 0.59 %; six continents 0.06 -> 0.005 %; the 48 states default 0.21 -> 0.003 %, `bbox` 0.56 -> 0.21 %, `convex_hull` 0.004 -> 0.39 %, `ElasticBoundary` 0.57 -> 0.01 %; Asia, Africa, North and South America, Oceania all below 0.35 %. Run time on these cases is up to about 2 times that of main (more diagrams per fit: the line search and the revival of empty cells). 40 random connected outlines: 40 / 40 converge on both, 2.0 s versus 4.8 s in total.

Tests: `tests/test_voronoi_cartogram.py` (new: the random outlines of separate parts, which fail on main; Europe by population; the dual gradient), `test_voronoi_options.py`, `test_voronoi_landmarks.py`, `test_voronoi_plot_vocabulary.py`, `test_voronoi_proportional_style.py`, `test_voronoi_sphere_input.py` and the doctests of `voronoi_cartogram` pass; mypy and pre-commit (twice) pass. One existing test, `test_prescale_is_what_fixes_the_areas`, asserted the defect (Alaska and Hawaii miss their areas without `prescale_components`); it now asserts that the areas reach `area_error_tol` without it.

## Not covered

- `prescale_components` is not removed or deprecated; it no longer matters for the areas of the final fit.
- The sphere (#355) has its own solve and is not touched.
- No run on very large outlines (more than 100 000 vertices): the revival step holds a block of 20 000 vertices times the number of generators in memory.
- The `converged` metric of a run is still `False` when no `area_cv_tol` or `tol` stops the run, as before.

🤖 Generated with [Claude Code](https://claude.com/claude-code)

## Code

```python
from carto_flow.data import load_world
from carto_flow.voronoi_cartogram import create_voronoi_cartogram

world = load_world()
world = world[(world.pop_est > 0) & ~world.continent.isin(["Antarctica", "Seven seas (open ocean)"])]
result = create_voronoi_cartogram(world.to_crs(8857), weights="pop_est", projection=None)
```

![before and after, input outline in the first column](fig_before_after.png)
