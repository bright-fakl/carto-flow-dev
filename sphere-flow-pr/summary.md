---
title: "Flow cartogram on the sphere (sphere cartograms, phase 3)"
description: MorphOptions(domain="sphere") computes the contiguous cartogram of the whole earth, with a periodic equal-area plane and a Laplace-Beltrami velocity solve.
kind: pr
pr: 248
url: https://github.com/bright-fakl/carto-flow/pull/248
issue: 89
topic: flow
project: carto-flow
branch: feat/sphere-flow
base: feat/sphere-per-region
date: 2026-12-10 12:00
before: planar flow cartogram on an equal-area cylindrical projection
after: feat/sphere-flow @ 0c96336
related: sphere-helpers-pr, sphere-per-region-pr, sphere-cartograms-study
inputs: Natural Earth world countries (bundled), edges densified to 2 degrees; population and a synthetic variable (area x 2^U(-1,1), seed 0).
---

## Figures

figure: fig_pop_est.png — World without Antarctica by population, grid 512, in the equal-area plane. Planar moves the two sides of longitude 180 independently; sphere treats them as neighbors.

figure: fig_globes_pop_est.png — Population cartogram with Antarctica on four orthographic globes, input above. The view centered on 180 shows the antimeridian, the last one the south pole.

figure: fig_equal_earth.png — Sphere results on Equal Earth, population above, synthetic variable below. For population, empty high-latitude land (Greenland, northern Canada) is squeezed into thin strips near the pole: please judge.

figure: fig_syn.png — Synthetic variable without Antarctica.

figure: fig_pop_est_antarctica.png — World with Antarctica by population.

figure: fig_syn_antarctica.png — World with Antarctica, synthetic variable.

figure: fig_globes_syn.png — Synthetic variable on the globes.

## Comparison with the planar morph

"planar" is the existing morph on an equal-area cylindrical projection, "sphere" is domain="sphere". Same iteration limit (500) and default stop rules. "mean on the earth" is the geodesic area error of the longitude/latitude output, with the library's floor for very small targets; "no inverse" means that vertices left the projection and `to_lonlat` fails.

| input | variable | domain | grid | status | iterations | seconds | mean % | median % | max % | mean on the earth % |
|---|---|---|---|---|---|---|---|---|---|---|
| world | pop_est | planar | 256 | stalled | 500 | 0.6 | 11.2 | 0.896 | 2.21e+04 | no inverse |
| world | pop_est | sphere | 256 | completed | 500 | 1.1 | 3.95 | 0.245 | 1.09e+04 | 3.96 |
| world | pop_est | planar | 512 | completed | 500 | 1.2 | 4.95 | 0.124 | 1.25e+04 | no inverse |
| world | pop_est | sphere | 512 | completed | 500 | 1.8 | 3.8 | 0.355 | 7.06e+03 | 3.79 |
| world | synthetic | planar | 256 | stalled | 180 | 0.5 | 3.9 | 0.407 | 150 | no inverse |
| world | synthetic | sphere | 256 | converged | 170 | 0.6 | 2.0 | 1.44 | 9.94 | 2.01 |
| world | synthetic | planar | 512 | converged | 135 | 0.4 | 1.39 | 0.593 | 9.82 | no inverse |
| world | synthetic | sphere | 512 | converged | 69 | 0.3 | 1.79 | 1.49 | 8.38 | 1.83 |
| without Antarctica | pop_est | planar | 256 | stalled | 390 | 0.4 | 11.3 | 0.71 | 2.85e+03 | no inverse |
| without Antarctica | pop_est | sphere | 256 | completed | 500 | 1.0 | 1.58 | 0.323 | 174 | 1.58 |
| without Antarctica | pop_est | planar | 512 | completed | 500 | 0.7 | 2.4 | 0.224 | 1.43e+03 | no inverse |
| without Antarctica | pop_est | sphere | 512 | completed | 500 | 1.6 | 1.43 | 0.473 | 128 | 1.43 |
| without Antarctica | synthetic | planar | 256 | stalled | 110 | 0.3 | 5.04 | 0.476 | 122 | 5.04 |
| without Antarctica | synthetic | sphere | 256 | converged | 402 | 0.9 | 0.591 | 0.157 | 9.91 | 0.596 |
| without Antarctica | synthetic | planar | 512 | converged | 350 | 0.6 | 0.77 | 0.382 | 9.84 | 0.78 |
| without Antarctica | synthetic | sphere | 512 | converged | 85 | 0.3 | 0.989 | 0.749 | 8.7 | 0.995 |

Population does not converge in either domain: many countries are smaller than a grid cell.

## Acceptance checks (synthetic variable with Antarctica, grid 512)

- Round trip: areas of the longitude/latitude output differ from the areas in the plane by at most 0.008 %.
- Antimeridian: 20 vertex pairs at longitude 180 stay within 1e-8 m of each other.
- Poles: no vertex beyond a pole line; all 362 vertices on a pole line stay on it.
- Total area on the earth changes by 0.2 %.
- Moving the input by a whole number of grid cells in longitude moves the result by the same amount (difference 1e-7 m).
- Planar mode: US states and world, one thread, differ from the base branch by at most 3e-9 m.

## Decisions to check

- One PR for phases 3a, 3b and 3c. The Laplace-Beltrami solver is the only sphere solver; the reflecting DCT solver of phase 3a was not built.
- Step size: follows the largest speed on the sphere. With the planar speed, which is large near the poles, the population map with Antarctica ended at 82 % mean error instead of 3.8 %.
- Plots and `get_geometry` use the equal-area plane; `to_geodataframe` returns longitude and latitude.
- Not supported in sphere mode (raises): ladders of grids, `Dx`/`Dy`, `anisotropy`, `density_mod`, `prescale_components`, validity repairs, center rasterization, landmarks, displacement coordinates.
- Some output regions are self-intersecting, as in the planar morph (2 to 3 for population, none for the synthetic variable); validity repair is not available in sphere mode.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).
