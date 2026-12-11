---
title: "Sphere flow cartogram across the poles (longitude-latitude solver)"
description: MorphOptions(domain="sphere") now solves on a longitude-latitude grid without pole error and moves vertices on the sphere, so regions on a pole (Antarctica, polar cells) leave it and reach their targets, and a region can come to enclose both poles. Compare the polar regions before and after; planar results are unchanged.
kind: pr
pr: 265
url: https://github.com/bright-fakl/carto-flow/pull/265
issue: 89
topic: flow
project: carto-flow
branch: sphere-pole-solver
base: main
date: 2026-12-11 03:40
updated: 2026-12-11 13:30
before: origin/main @ d04caec
after: sphere-pole-solver @ d4b3eb9
inputs: T0 Natural Earth countries with |representative latitude| < 30, values area x 2^U(-1,1); T1 Natural Earth countries (with Antarctica) densified to 2 degrees, pop_est; T1eq T1 turned by 90 degrees about the y axis so that Antarctica lies on the equator; T2 82 spherical Voronoi cells covering the sphere with one cell on each pole, values area x 2^U(-1,1); T3 the same cells, north cap 8 x its area, south cap 1/8 of its area; L lunes between meridians -180, 0, 60 and 180 (densified to 2 degrees) with a 20 x 20 degree island in the first, values 4, 1, 1, 0.05. All at grid 256, default options.
related: sphere-pole-study, sphere-3-0-decisions, sphere-flow-pr
---

Method (b) of the pole study, built into the library. All errors are geodesic areas of the output regions on the sphere against `value share x total area`, with the library's error floor (1e-3 of the mean target). "Polar" regions have a vertex above 66.5 degrees or a ring around a pole.

## What changed

- **Grid**: longitude-latitude, `grid` cells around the equator and `grid / 2` from pole to pole (256 x 128 by default), instead of the cylindrical equal-area grid (256 x 81).
- **Solver**: finite-volume Laplace-Beltrami operator, FFT in longitude and one tridiagonal system per wavenumber. The poles are points, not boundaries. The gradient next to a pole uses the cells on the opposite meridian.
- **Vertices** move on the sphere in 3-D and are put back on it, so they cross the poles. A ring that goes around a pole is closed along that pole wherever its area or coverage is needed.
- **A region that encloses both poles** (a lune between two meridians once the poles move off its corners) is the band of the whole earth with the rest of the earth as a hole. Its ring alone cannot tell it from a region between the poles; the morph follows each ring and counts a jump of its area by a whole sphere. In longitude and latitude such a region is a polygon spanning -180 to 180 and both poles, and it is read back the same way.
- **Options that do nothing on the sphere now raise**: `prescale_coords` and a grid margin or squareness (`GridSpec(margin=..., square=...)`, `grid_margin`, `grid_square`). `parallel_density` stays accepted: it is ignored with the default exact rasterization in the plane as well.
- **Planar results are unchanged.** Five planar configurations on the bundled US states (default, grid 512, `validity="repair-crossings"`, `LadderSpec`, `Dx=2`) give identical coordinates before and after, up to the known run-to-run noise of the parallel kernels (max 3.5e-9 m, the same as between two runs of the old code).

## Results, grid 256

| case | | status | iterations | time (min of 3) | polar mean / max % | other mean / max % | invalid |
|---|---|---|---|---|---|---|---|
| T0 | before | converged | 49 | 0.17 s | - | 1.38 / 7.5 | 0 |
| T0 | after | converged | 116 | 0.30 s | - | 0.68 / 7.6 | 0 |
| T1 | before | completed | 500 | 1.11 s | 1379 / 10875 | 0.72 / 8.3 | 2 |
| T1 | after | completed | 500 | 1.58 s | 75 / 511 | 1.61 / 18.1 | 2 |
| T1, 2000 it. | before | stalled | 780 | 1.7 s | 937 / 7403 | 1.51 / 13.2 | 2 |
| T1, 2000 it. | after | converged | 1902 | 5.5 s | 3.6 / 26.9 | 0.25 / 7.7 | 10 |
| T2 | before | converged | 51 | 0.15 s | 1.85 / 9.4 | 0.87 / 2.0 | 1 |
| T2 | after | converged | 46 | 0.16 s | 1.82 / 9.8 | 1.95 / 6.3 | 0 |
| T3 | before | completed | 500 | 0.77 s | 2.52 / 22.7 | 2.12 / 4.1 | 1 |
| T3 | after | converged | 102 | 0.24 s | 0.40 / 6.8 | 0.14 / 0.4 | 0 |

Single regions:

| case | region | before | after |
|---|---|---|---|
| T1, 500 it. | Antarctica | 10875 % | 511 % |
| T1, 500 it. | Greenland | 159 % | 87 % |
| T1, 2000 it. | Antarctica | 7403 % | 26.9 % |
| T1, 2000 it. | Greenland | 88 % | 1.6 % |
| T2 | north cap / south cap | 2.4 / 7.5 % | 2.3 / 2.6 % |
| T3 | north cap / south cap | 5.4 / 22.7 % | 0.7 / 6.8 % |

Time per iteration is 1.0-1.5 x that of the old solver (T1: 3.2 against 2.2 ms). The 3-D vertex move costs more than the planar one; T3 and T1 at 2000 iterations finish sooner because they converge. The machine was shared during the measurements; times are the minimum of three runs.

## Regions from pole to pole (L)

Both solvers converge with the same errors (mean 3.5 %, max 9 %; 87 iterations before, 83 after). Before, the poles cannot move, so all lunes stay pinned to both poles and the small lunes keep thin strips up to them. After, the poles move into the large lune, which then encloses both, and the two small lunes become lens-shaped regions away from the poles. Areas in this case are measured in the equal-area plane, because `geodesic_area` does not measure a polygon that encloses both poles (its pole-line edges are not geodesics).

## Antarctica on the equator (T1eq)

T1 needs about 2000 iterations because Antarctica must shrink to 1/1000 of its area, not because it lies on a pole. Turned so that Antarctica lies on the equator, both solvers behave alike: Antarctica 690 % (before) and 862 % (after) after 500 iterations, 82 % and 115 % after 2000, and in both it ends as a thin filament (compactness 635-715 x worse than the input). With the new solver, Antarctica on the pole (T1) shrinks as far as on the equator.

## The control case T0: 116 against 49 iterations

This is grid alignment, not a property of the solver. The slowest region is a thin country narrower than one cell (Gambia). Over grids 240, 248, 256, 264 and 272 and half-cell shifts of the input, both solvers need 44-118 iterations: median 61.5 (after) and 71.5 (before). Grid 256 happens to be a good alignment for the old grid and a bad one for the new grid. No fix was needed; the final errors at grid 256 are lower after (0.68 % mean against 1.38 %).

## Tests added

Lunes from pole to pole, with values that put a different lune around both poles, reach their targets and give the same areas after the conversion to longitude and latitude and back; with an island in the lune around both poles, plot, animation, validity repair, save/load and a second workflow pass work; the newly rejected options raise. Solver against spherical harmonics of degree 1 and 3 (error below 0.5 % of the largest speed, also for vertices on a pole); the result does not depend on where the poles are (input turned on the sphere, morphed, turned back: median border shift below 0.1 cell); a polar cap reaches its target and leaves the pole; a hole around a pole; regions that meet at a pole keep a common corner; validity repair, plot, animation, save/load and a second workflow pass with rings around a pole.

## Not supported

- A hole that comes to enclose both poles raises a `ValueError` (it would need a region that encloses both poles inside a region that encloses both poles).
- A ring that starts or stops going around a pole gains or loses the three closure vertices, and a region that starts or stops enclosing both poles gains or loses the band, so the linear animation of snapshots across that moment raises; `interpolation="nearest"` works. A small fix exists: when the two keyframes of a region differ in vertices, draw that region from the nearer keyframe instead of raising, only for `domain="sphere"` (about 10 lines in `animation.py`: a flag through `_fast_precompute_paths` to `_interpolate_rings_to_path`). It is not part of this PR.
- `save_internals` fields are on the longitude-latitude grid, with east and north speeds.
- Shrinking a region by a factor of 1000 gives a filament (Antarctica in T1 and T1eq), as in the plane; long runs leave a few invalid regions (10 in T1 at 2000 iterations).

figure: fig_T0_n500.png - T0, |lat| < 30 (control): same result quality, lower mean error after.
figure: fig_T1_n500.png - T1, 500 iterations: before, Antarctica stays on the south pole and keeps its area; after, it has left the pole and shrinks.
figure: fig_T1_n2000.png - T1, 2000 iterations: after converges (Antarctica 27 %, Greenland 1.6 %); before stalls with Antarctica at 7400 %.
figure: fig_T1eq_n2000.png - T1eq, Antarctica on the equator, 2000 iterations: both solvers alike; Antarctica ends as a filament in both.
figure: fig_T2_n500.png - T2, cells covering the sphere: both converge; the south cap reaches 2.6 % after against 7.5 % before.
figure: fig_T3_n500.png - T3, north cap x 8, south cap / 8: after converges in 102 iterations with all regions within 7 %; before ends at 22.7 % for the south cap after 500.
figure: fig_L_n500.png - L, lunes from pole to pole: before, all lunes stay pinned to both poles; after, the large lune encloses both poles and the small lunes leave them. Same errors.

Figures: `make_figures.py` (its header says how to run it against both commits).
