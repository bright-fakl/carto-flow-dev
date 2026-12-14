---
title: "Sphere flow cartogram near the poles"
description: Why the whole-earth flow cartogram fails at the poles, and two remedies compared on four test cases. (a) moves the method's poles to empty places; (b) uses a latitude-longitude grid, a solver without pole error and vertex moves on the sphere. Recommendation (b).
kind: exploration
issue: 89
url: https://github.com/bright-fakl/carto-flow/issues/89
topic: flow
project: carto-flow
status: led-to
related: sphere-3-0-decisions, sphere-flow-pr, sphere-cartograms-study
date: 2026-12-10 23:58
before: feat/sphere-flow @ 0c96336 (PR 248), MorphOptions(domain="sphere") at grid 256
after: prototype only (scripts/); nothing in the library changed or pushed
inputs: Natural Earth world countries densified to 2 degrees (177 regions with Antarctica, population); 82 spherical Voronoi cells covering the whole sphere with one cell on each pole (seed 1, borders densified to 1.5 degrees); world countries with |latitude| < 30 as control. Areas on the authalic sphere, R = 6371007.2 m.
closed: 2026-12-14 01:27
---

The library is unchanged. The prototype runs the library's own morph loop through a small hook (`scripts/library_hook.diff`), with the same step rules, stop rules, best-iterate logic and default options: 500 iterations, dt 0.2, grid 256. All errors are geodesic areas of the output regions on the sphere. They are computed from the output vertices with great-circle edges and compared against `value share x total area`, with the library's error floor (1e-3 of the mean target). Labels: **[measured]**, **[lit]** from the literature, **[inference]** not tested.

## 1. Result and recommendation

| method | what it is | verdict |
|---|---|---|
| M0 | PR 248 as it is | Fails. A region on a pole cannot leave it: Antarctica ends at 10 800 % error, and at 7 400 % with 2 000 iterations. The velocity in the pole rows is 68 % wrong at any grid size. Results depend on where the coordinate poles are: borders move up to 2 100 km when the input is rotated. |
| M0fix | M0 with the pole-row derivative fixed | Fails. For a motion over the pole, the error in the pole rows drops only to 38 %. Antarctica ends at 6 200 %. |
| (a) M1 | M0fix; the input is rotated so that the method's poles lie where there is no data, and the result is rotated back | Passes for maps that leave an empty place at both ends of some axis (world map: 24 degrees from the nearest land). A map that covers the sphere has no such axis. The poles then fall inside two regions, and those regions are pinned as in M0. The CEA solver error remains, but in empty areas. |
| (b) M2 | Latitude-longitude grid, finite-volume Laplace-Beltrami solve, gradient across the pole, vertices moved on the sphere, rings around a pole closed again for every rasterization | Passes all criteria on the four test cases. Run time is 1.5 to 3 times that of M0 in the prototype. |

Recommendation: **(b) M2**.
- It works for any whole-earth map, including maps without gaps.
- Regions on a pole can leave it.
- At grid 256 the solver error is below 0.6 % of the largest speed everywhere, the poles included (below 0.2 % for degree 5 and lower).
- It needs no new dependency: numpy, scipy and numba only.

(a) is cheaper to add. It leaves the pole problem in place for maps that cover the sphere, and it keeps a solver that is wrong near its own poles.

Spherical harmonics are not needed. The accuracy problem lies in the grid that PR 248 uses (section 2), not in a Poisson solve on a latitude-longitude grid. Section 9 estimates the work.

## 2. What causes the pole problem

1. **Grid in sin(latitude).** The CEA grid of PR 248 has rows of equal height in `s = sin(latitude)`. At grid 256 the top row spans 77.2 to 90 degrees. Near a pole, a smooth field on the sphere that varies with longitude behaves like `sqrt(1 - s^2)`, which is not smooth in `s`. As a result, the finite-volume solve and its derivative are inaccurate in the last rows at every grid size. The `np.pad(mode="edge")` derivative makes it worse. [measured, section 4]
2. **Pole lines.** Each pole is a whole edge of the plane, and a vertex on that edge can only move along it. So a region that contains a pole cannot move off the pole. A region that shrinks a lot becomes a disk on the pole that cannot shrink further. [measured, T1]
3. **Coordinate dependence.** Both effects happen at the poles of the coordinates, so the result depends on how the input is oriented. [measured, rotation test]

## 3. Literature

- Gastner and Newman (2004, PNAS) describe the planar diffusion cartogram that carto-flow follows. [lit]
- Li and Aryana (2018), "Diffusion-based cartogram on spheres", Cartography and Geographic Information Science, extend Gastner-Newman to the sphere. They state that the method needs no boundary conditions and does not depend on how the input is rotated. I could not read the full text, so I do not know their discretization. [lit]
- Lyu, Lui and Choi (2024), "Spherical density-equalizing map for genus-0 closed surfaces", SIAM J. Imaging Sciences (arXiv 2401.11795), work on a triangle mesh on the sphere [lit]:
  - cotangent Laplace-Beltrami operator and implicit diffusion steps;
  - vertices are moved in 3-D and put back on the sphere;
  - folds are removed with a Beltrami-coefficient correction, computed in stereographic projections from the north and from the south pole.

  The mesh has no pole problem.
- Atmospheric models avoid the latitude-longitude pole with spectral transforms on Gaussian grids, overlapping Yin-Yang grids or cubed-sphere grids. Their pole problem is mainly the time-step limit that explicit dynamics have on the small polar cells. An elliptic solve (Poisson or Helmholtz) on a latitude-longitude grid, with an FFT in longitude and one tridiagonal system per wavenumber, is a standard direct method; FISHPACK's solver for the surface of the sphere works this way. [lit, from memory; not rechecked for this page]

Conclusion for carto-flow: the flow needs one Poisson solve per recomputation and no explicit time step on the grid, so the classic pole problem does not apply. Three things matter, and M2 does all three:
1. a grid that resolves the polar caps;
2. a gradient that is correct across the pole;
3. vertices that move on the sphere, not in a plane.

The alternatives each have a cost:
- Mesh methods (Lyu et al.) also do (3) and handle any orientation, but they need a mesh that follows the regions and a fold repair.
- Spherical harmonics would add a dependency or a self-written Legendre transform, and they ring on the discontinuous density.
- Yin-Yang and cubed-sphere grids need interpolation between patches and an iteration between them.

None of these was built (section 10).

## 4. Solver accuracy against exact solutions

The right-hand sides are spherical harmonics, written as harmonic polynomials `Re((a.p)^l)` with a complex null vector `a`. They cover degrees 1, 2, 3, 5 and 8 on tilted axes and are given as cell averages. The exact velocity is the surface gradient of `-Y/(l(l+1))`. The error is the largest vector error divided by the largest exact speed, in % [measured, `scripts/test_solver.py`].

| grid | degree | M0: cells above 75 deg | M0: below | M0fix: above 75 deg | M2: above 75 deg | M2: below | M2: at the pole, interpolated | M0/M0fix: vertex on a pole line |
|---|---|---|---|---|---|---|---|---|
| 128 | 1 | 68 | 8.9 | 39 | 0.03 | 0.03 | 0.08 | 100 |
| 256 | 1 | 68 | 8.7 | 38 | 0.01 | 0.01 | 0.02 | 100 |
| 512 | 1 | 68 | 3.7 | 38 | 0.00 | 0.00 | 0.00 | 100 |
| 256 | 3 | 23 | 2.4 | 11 | 0.04 | 0.07 | 0.03 | 27 |
| 256 | 5 | 41 | 4.1 | 25 | 0.17 | 0.17 | 0.17 | 47 |
| 256 | 8 | 67 | 5.1 | 49 | 0.52 | 0.50 | 0.15 | 59 |
| 512 | 8 | 63 | 2.1 | 36 | 0.13 | 0.12 | 0.05 | 59 |

"Vertex on a pole line": such a vertex cannot move, so its error is the whole exact speed at the pole. M2 converges at second order everywhere, the poles included.

figure: fig_solver.png — Velocity error in the polar caps against grid size. Left: degree 1, where the pole itself moves. Right: degree 5 on a tilted axis. M2 (green) is 100 to 1 000 times more accurate and improves as the grid gets finer; the CEA grid does not.

## 5. Methods compared

- **M0**: PR 248 unchanged, grid 256 x 81 cells.
- **M0fix**: the pole-row derivative is replaced by the mean of the fluxes through the two faces of a cell, with zero flux through the pole face. About 10 lines.
- **M1, choice (a)**:
  - Axis choice: 6 000 candidate axes on a Fibonacci sphere. For each axis, both ends are measured by their distance to the nearest input vertex, or zero if the end lies inside a region. The axis whose worse end is farthest from the data is rotated to the poles, M0fix runs, and the result is rotated back.
  - Fallback: when every axis has an end inside a region, there is no free placement. The fallback takes the axis whose ends are farthest from any border, so both poles lie inside regions, and those two regions are pinned to the poles as in M0.
  - Clearances found: for the world countries the axis lies at 166 E, 24 N (Pacific), with its antipode in the South Atlantic, 24 degrees from land. For the control map, 51 degrees. For the whole-sphere maps, none.
- **M2, choice (b)**:
  - Grid: 256 x 128 equal-angle cells.
  - Density: rasterized in (longitude, latitude) with the library's exact coverage kernel; each region's density is its value divided by its spherical area.
  - Poisson equation: finite volumes, with an FFT in longitude and one tridiagonal system per wavenumber (the library's `_solve_modes`). Face lengths are zero at the poles.
  - Gradient: a 3-D vector at the cell centers. For the latitude derivative of the first and last row, the neighbor across the pole is the same row at the opposite longitude.
  - Velocity at a vertex: bilinear interpolation of the three Cartesian components in (longitude, latitude), using the rows across the pole. At the pole itself this gives the same vector for every longitude.
  - Moves: a vertex moves to `p + dt v` and is then normalized back onto the sphere.
  - Rings: regions are stored without seam or pole edges. For each rasterization, a ring whose longitude winds once around the axis is closed along the pole on its left side. A region can therefore leave a pole, and another region can take its place.
  - Stop rules: they use the spherical areas of the rings.

## 6. Measurements

Test cases:
- T1: world countries with Antarctica, population.
- T2: 82 Voronoi cells covering the sphere, one on each pole, values `area x 2^U(-1,1)`.
- T3: the same cells; the north cap must grow 8 times, the south cap must shrink 8 times, the others get `area x 2^U(-0.5,0.5)`.
- T0 (control): countries with |latitude| < 30, values `area x 2^U(-1,1)`.

Definitions:
- **Area error**: `2^|log2(area/target)| - 1`, in %.
- **Polar regions**: input regions that have a vertex above 66.5 degrees latitude or contain a pole. In T1 these are Canada, USA, Russia, Norway, Greenland, Sweden, Finland and Antarctica.
- **Compactness loss** (shape distortion): the Polsby-Popper compactness `4 pi A / P^2` of the largest part of the input, divided by that of the output. 1 means unchanged; above 1 means less compact; a strip has a large value.
- **Invalid**: output regions whose polygon is not valid.
- **Overlap**: the sum of region areas minus the area of their union, in % of the earth.
- **Rotation shift**: the input is rotated by Rz(40) Ry(50) Rz(10), morphed, and the result rotated back. For each region, the distance from each border vertex to the nearest border vertex of the unrotated result is taken; the per-region mean and maximum are computed. The table gives the median of the means and the largest maximum. One cell at grid 256 is 156 km.

| case | grid | method | status | iter. | s | polar mean % | polar max % | other mean % | other max % | compactness loss polar max | others median / max | invalid | overlap % | rotation shift median / max km |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 256 | M0 | completed | 500 | 0.7 | 1 370 | 10 800 | 0.74 | 8.3 | 209 | 1.26 / 19.0 | 3 | 4e-6 | 90 / 2 140 |
| T1 | 256 | M0fix | completed | 500 | 0.6 | 791 | 6 180 | 1.24 | 16.6 | 105 | 1.24 / 8.2 | 3 | 5e-7 | 57 / 886 |
| T1 | 256 | (a) M1 | completed | 500 | 0.7 | 123 | 872 | 1.65 | 10.1 | 107 | 1.22 / 5.3 | 1 | 4e-7 | 9.6 / 57 |
| T1 | 256 | (b) M2 | completed | 500 | 1.8 | 70 | 477 | 1.67 | 18.9 | 252 | 1.19 / 6.2 | 2 | 6e-7 | 31 / 252 |
| T1 | 512 | M0 | completed | 500 | 1.2 | 892 | 7 030 | 0.96 | 6.8 | 123 | 1.19 / 12.9 | 4 | 9e-7 | 52 / 925 |
| T1 | 512 | (a) M1 | completed | 500 | 1.2 | 115 | 782 | 1.34 | 6.2 | 250 | 1.19 / 8.2 | 3 | 1e-6 | 2.0 / 29 |
| T1 | 512 | (b) M2 | completed | 500 | 2.3 | 68 | 446 | 1.02 | 4.1 | 478 | 1.18 / 9.2 | 2 | 8e-7 | 17 / 126 |
| T2 | 256 | M0 | converged | 51 | 0.2 | 1.77 | 9.8 | 0.84 | 1.9 | 1.43 | 1.10 / 1.67 | 0 | 0 | 22 / 645 |
| T2 | 256 | M0fix | converged | 52 | 0.1 | 0.80 | 7.9 | 0.18 | 0.52 | 1.42 | 1.10 / 1.66 | 0 | 0 | 16 / 639 |
| T2 | 256 | (a) M1, fallback | converged | 47 | 0.1 | 2.03 | 9.9 | 1.91 | 5.8 | 1.37 | 1.08 / 1.58 | 0 | 0 | 0.8 / 93 |
| T2 | 256 | (b) M2 | converged | 46 | 0.1 | 1.86 | 10.0 | 1.98 | 6.4 | 1.37 | 1.09 / 1.58 | 0 | 0 | 4.9 / 19 |
| T3 | 256 | M0 | completed | 500 | 0.5 | 3.4 | 7.8 | 1.82 | 4.1 | 4.75 | 1.00 / 1.63 | 1 | 9e-6 | 93 / 973 |
| T3 | 256 | M0fix | converged | 411 | 0.3 | 0.85 | 4.8 | 0.70 | 1.1 | 5.53 | 1.00 / 1.58 | 1 | 6e-7 | 58 / 551 |
| T3 | 256 | (a) M1, fallback | converged | 103 | 0.1 | 0.72 | 8.3 | 0.31 | 0.76 | 5.04 | 1.01 / 1.57 | 0 | 0 | 0.6 / 51 |
| T3 | 256 | (b) M2 | converged | 103 | 0.6 | 0.42 | 1.7 | 0.32 | 0.87 | 5.66 | 1.01 / 1.56 | 0 | 0 | 3.4 / 72 |
| T0 | 256 | M0 | converged | 49 | 0.2 | - | - | 1.38 | 7.5 | - | 1.03 / 2.10 | 1 | 4e-7 | 20 / 158 |
| T0 | 256 | M0fix | converged | 44 | 0.1 | - | - | 1.21 | 9.0 | - | 1.03 / 1.89 | 0 | 5e-7 | 19 / 120 |
| T0 | 256 | (a) M1 | converged | 48 | 0.1 | - | - | 1.60 | 8.7 | - | 1.02 / 2.11 | 1 | 8e-7 | 7.3 / 48 |
| T0 | 256 | (b) M2 | converged | 115 | 0.3 | - | - | 1.28 | 10.0 | - | 1.03 / 2.06 | 0 | 0 | 23 / 106 |

The regions on the poles:

| case | region | M0 | M0fix | (a) M1 | (b) M2 |
|---|---|---|---|---|---|
| T1 | Antarctica, error % (with rotated input) | 10 800 (945) | 6 180 (916) | 872 (831) | 477 (794) |
| T1 | Greenland, error % (with rotated input) | 161 (106) | 143 (102) | 115 (110) | 85 (123) |
| T2 | north cap / south cap, error % | 2.2 / 4.8 | 0.2 / 3.8 | 2.2 / 4.7 | 2.3 / 2.9 |
| T3 | north cap (grows x8), error % | 4.6 | 4.8 | 1.5 | 1.7 |
| T3 | south cap (shrinks x8), error % | 7.8 | 2.2 | 8.3 | 1.4 |
| T3 | south cap still contains the pole | yes (pinned) | yes (pinned) | no | no |

Population does not converge in 500 iterations with any method, as in the PR 248 report. Antarctica must shrink 143 000 times (12.2 million km2 to 86 km2), and Greenland 2 000 times.

To test whether the remaining error is a pole effect, I ran the same map rotated by Ry(90), which puts Antarctica on the equator; Greenland then lies near the equator too. I also allowed 2 000 iterations [measured, `scripts/exp_equator.py`]:

| iterations | input | method | status | iter. | s | Antarctica % | Greenland % | mean % |
|---|---|---|---|---|---|---|---|---|
| 500 | as given | M0 | completed | 500 | 0.7 | 10 800 | 161 | 62.8 |
| 500 | as given | (a) M1 | completed | 500 | 0.7 | 872 | 115 | 7.2 |
| 500 | as given | (b) M2 | completed | 500 | 1.8 | 477 | 85 | 4.8 |
| 500 | Antarctica on the equator | M0 | completed | 500 | 0.7 | 681 | 90 | 5.7 |
| 500 | Antarctica on the equator | (a) M1 | completed | 500 | 0.7 | 755 | 96 | 5.5 |
| 500 | Antarctica on the equator | (b) M2 | completed | 500 | 1.8 | 863 | 119 | 6.3 |
| 2000 | as given | M0 | stalled | 780 | 0.9 | 7 360 | 91 | 43.5 |
| 2000 | as given | (a) M1 | completed | 2000 | 2.4 | 121 | 5.4 | 1.9 |
| 2000 | as given | (b) M2 | converged | 1616 | 5.7 | 9.9 | 3.7 | 1.3 |
| 2000 | Antarctica on the equator | M0 | stalled | 1550 | 1.8 | 150 | 9.0 | 2.1 |
| 2000 | Antarctica on the equator | (a) M1 | completed | 2000 | 2.4 | 99 | 5.0 | 2.2 |
| 2000 | Antarctica on the equator | (b) M2 | completed | 2000 | 7.0 | 99 | 3.9 | 1.0 |

So with M1 and M2, a polar region reaches its target as well as the same region placed on the equator. M2 does even better: it is the only run that converges. With M0 a polar region does not: 7 360 % on the pole against 150 % on the equator.

Shape:
- Extreme shrinking turns a region into a filament with every method and in every position; Antarctica on the equator has a compactness loss of 114 to 352. This comes from the diffusion cartogram, not from the pole. At the pole, M0 hides it by keeping Antarctica as a disk on the pole that is 74 times too large.
- Regions that do not shrink by orders of magnitude have the same compactness loss with all methods, within the range of the other regions:
  - Canada 3.6 to 4.2 and Russia 3.3 to 3.6 (Norway, Sweden, Finland and the USA likewise);
  - T3 south cap 4.8 to 5.7;
  - T2 caps 1.2 to 1.4.
- The "strips" in the PR 248 Equal Earth figure come mostly from Equal Earth's own stretching near its pole lines. On the globe views below, these regions are not strips.

## 7. Figures

figure: fig_T1.png — World by population, 500 iterations. Rows: input, M0, M1, M2. Columns: north pole and south pole (orthographic), world (Equal Earth). Color: log2(area / target). M0 leaves Antarctica as a red disk on the south pole; M1 and M2 shrink it to a filament off the pole.

figure: fig_T1long.png — The same map with up to 2 000 iterations. M2 converges (Antarctica 9.9 %, Greenland 3.7 %); M0 stalls with Antarctica on the pole.

figure: fig_T2.png — Whole sphere, 82 cells. All methods converge, and the caps keep their shapes.

figure: fig_T3.png — Whole sphere; the north cap grows 8 times and the south cap shrinks 8 times. In M0 the south cap stays on the pole and is 7.8 % too large after 500 iterations. In M1 and M2 it shrinks and moves off the pole.

figure: fig_T0.png — Control, countries between 30 S and 30 N. All methods give the same picture.

figure: fig_rotation_T1.png — Rotation test, south pole. Black is the result for the input as given; red is the result for the rotated input, rotated back. M0 differs most on and around Antarctica.

figure: fig_rotation_T3.png — Rotation test for T3, south pole. M0's south cap depends on where the coordinate pole is; M1 and M2 give the same borders within a fraction of a cell.

## 8. Pass criteria

| criterion | M0 | M0fix | (a) M1 | (b) M2 |
|---|---|---|---|---|
| polar regions reach targets like others | no (T1, T3 not converged) | no (T1) | yes where a free axis exists (T1, T0); T2 and T3 pass by the fallback, which pins two other regions | yes (T1 converges with 2 000 iterations; T2 and T3 polar errors like the others) |
| no strips | caps stay disks; Antarctica stays a disk that is too large | same | same as M2 | filaments only for 100-fold and larger shrinking, as anywhere on the sphere |
| topology valid | 0 to 4 invalid regions, overlap below 1e-5 % | same | same | same (0 to 2 invalid; these come from the morph and also occur in the planar method) |
| run time comparable | 0.1 to 0.7 s | same | same, plus 0.05 s for the axis | 1.5 to 3 times M0 (0.1 to 1.8 s); prototype in Python, see section 9 |
| independent of the coordinate poles | no: shifts up to 2 140 km | no: up to 886 km | yes: median 0.6 to 10 km (the axis follows the data) | yes: median 3 to 31 km, max 19 to 252 km (below 2 cells; in runs that do not converge, the grid orientation changes the path) |
| solver accurate at the poles | no: 68 % | no: 38 % | no, but the poles lie in empty places | yes: 0.02 to 0.5 % |
| control (T0) unchanged | - | yes | yes | same errors (mean 1.28 % against 1.38 %); 115 iterations instead of 49 (not investigated) |
| works for any whole-earth map | no | no | no: a map without gaps has no free axis | yes |

## 9. Work to put M2 into the library

| part | content | size |
|---|---|---|
| solver | `LatLonSolver` in `flow_cartogram/sphere.py`, replacing `SphereVelocityComputer`: FFT plus `_solve_modes`, gradient across the pole, 3-D velocity. `sphere_grid` returns nx x nx/2. | about 80 lines |
| moves | numba kernel: bilinear lookup of the 3-D field with the rows across the poles, the move on the sphere, and the conversion back to unwrapped x and y | about 60 lines |
| state | Input normalization: remove seam and pole-line vertices (rings of unit vectors). A closure rule for rings around a pole, including holes around a pole, which the prototype does not handle. Spherical ring areas in numba for the stop rules. | about 120 lines |
| loop | `algorithm.py`: the sphere branches for density, areas and moves; the hook in `scripts/library_hook.diff` shows where they go | about 30 lines |
| output | `from_plane`, plots, `get_geometry`, animations and validity checks must close rings around a pole. The decision to plot in Equal Earth by default (decisions page, section 2) makes this simpler. | about 80 lines |
| tests and docs | A harmonic accuracy test that includes the poles, a cap that leaves a pole, rotation invariance, T1/T2/T3 regression and run time. Remove "pole lines are fixed" from the docs. | about 250 lines |

This is one PR on top of 248 (or one that replaces its solver), about 600 lines with tests, two to three working sessions. The prototype's extra run time comes from Python code that runs every iteration (spherical areas, conversion to 3-D). Numba kernels should bring it close to M0, but that is not measured.

For comparison, M1 in the library is the axis choice and rotation wrapper plus the derivative fix: about 150 lines with tests, one session. It would need an error or a warning for maps without a free axis.

## 10. Constants, dependencies, not verified

Constants of M2 (none were tuned on the test cases):
- The grid has half as many rows as columns.
- Input only: vertices within `1 - sin(lat) < 1e-12` of a pole are treated as the pole, and duplicate and seam vertices within 1e-9 on the unit sphere (6 mm) are removed.
- A ring whose fan area is up to 1e-9 sr below zero is treated as degenerate, with area 0. This rule fixed a real failure on a 3-vertex sliver of Mozambique.
- The spherical area sum uses one fixed reference direction.
- The step rules are the library's own and unchanged: dt 0.2, recompute every 10 iterations, 500 iterations.

Constants of M1: 6 000 candidate axes (spacing about 2.6 degrees); clearance is measured to the nearest vertex. M0fix has none. All of these hold on all four cases.

Dependencies: M2 needs none. In case a later change wants a spherical-harmonics library, I checked PyPI. None was installed or run.
- **pyshtools 4.14.1** (BSD-3): wheels for CPython 3.10 to 3.14 on Linux x86_64/aarch64, macOS arm64 (macOS 15 and later only, no Intel macOS) and Windows amd64.
- **ducc0 0.42** (GPL-2.0 or later): wheels for all three systems, but its license does not suit an MIT library.
- **shtns 3.8**: source distribution only; needs a compiler and FFTW; no Windows.

Not verified:
- Spherical harmonics, Yin-Yang, cubed-sphere and mesh solvers were not built; their comparison comes from the literature.
- The prototype does not handle holes that wind around a pole (a ring-shaped region around a pole).
- An edge that passes within a fraction of a degree of a pole is rasterized as a straight line in (longitude, latitude), not as a great circle. No test targeted this case.
- Coverage of the runs: one rotation of the input, one seed per synthetic case, grids 256 and 512 (512 only for T1), default options. No other whole-earth data sets were tried, for example oceans or gridded data.
- The library parts that work on plane geometries (plots, animations, validity repair, `to_geodataframe`) were not tried with rings around a pole.
- Why M2 needs 115 iterations on the control, where M0 needs 49.
- Li and Aryana's numerical method (full text not available to me).

## 11. Files

`scripts/` holds the prototype:
- `spherelib.py`: geometry on the sphere, the measurements, the M2 backend and the M1 axis choice;
- `cases.py`: the four test cases;
- `run_cases.py`: all methods and the rotation test;
- `test_solver.py`: the accuracy test of section 4;
- `exp_equator.py`: Antarctica on the equator and the 2 000-iteration runs;
- `make_table.py` and `figures.py`: tables and figures;
- `library_hook.diff`: the hook and the M0fix switch, for feat/sphere-flow @ 0c96336;
- `tables.md` and `solver_accuracy.json`: raw output.

To run, apply the diff to a checkout, then run `PYTHONPATH=src python run_cases.py T1`. Outputs go to `out/`.
