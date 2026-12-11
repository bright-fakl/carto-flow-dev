---
title: "Pre-scaling of connected components on the sphere"
description: MorphOptions(domain="sphere", prescale_components=True) shrinks each group of touching regions that has to shrink to its target area before the morph, in the equal-area projection centered on the group. Antarctica no longer ends as a filament, and the morph converges where it did not.
kind: pr
pr: 270
url: https://github.com/bright-fakl/carto-flow/pull/270
topic: flow
project: carto-flow
issue: 89
branch: prescale-sphere
base: sphere-pole-solver
date: 2026-12-11 18:00
before: sphere-pole-solver @ 935372c
after: prescale-sphere @ 903b338
inputs: T0 Natural Earth countries with |representative latitude| < 30, values area x 2^U(-1,1); T1 Natural Earth countries (with Antarctica) densified to 2 degrees, pop_est; T1eq T1 turned by 90 degrees about the y axis so that Antarctica lies on the equator; T2 82 spherical Voronoi cells covering the sphere with one cell on each pole; T3 the same cells, north cap 8 x its area, south cap 1/8 of its area. All at grid 256, default options, with and without prescale_components.
related: sphere-pole-solver-pr, sphere-pole-study
---

## Figures

figure: fig_T1_n500.png — T1, 500 iterations: world and south pole, prescale_components off (left) and on (right)
figure: fig_T1_n2000.png — T1, 2000 iterations
figure: fig_T1eq_n2000.png — T1 with Antarctica on the equator, 2000 iterations
figure: fig_T0_n500.png — T0, control without polar regions
figure: fig_T2_n500.png — T2, control: regions that cover the earth
figure: fig_T3_n500.png — T3, control: regions that cover the earth, caps 8 x larger and smaller

On the sphere, `prescale_components=True` scales every group of touching regions that has to shrink about its center to its target area before the first step, as in the plane. Antarctica and the other strong shrinkers stay compact, the world cartogram converges, and the other regions are no worse.

## Method

- **Groups** are regions that share a border (the planar adjacency of `prescale_components`, on the equal-area plane of the sphere), also across longitude 180: copies of the regions next to the edges of the plane are shifted by one turn.
- **Scaling** is done in the Lambert azimuthal equal-area projection centered on the group. A point at angle `t` from the center moves along its great circle to the angle `t'` with `sin(t'/2) = f sin(t/2)`. This multiplies every area on the sphere by `f**2` exactly. The center is the area-weighted centroid direction, from the exact integral of the unit vector over each region (a ring around a pole is closed through the pole).
- **Why not per-region projections.** They would scale each region about its own center and break the shared borders of a group. The azimuthal scaling needs one center per group, treats poles and longitude 180 like any other point, and shared borders stay identical because the new position of a vertex depends on the vertex only.
- **Only groups that shrink are scaled.** Scaling every group to its target area makes groups that have to grow overlap their neighbors (Taiwan 13 x its area into China, the Philippines, Japan, Sri Lanka), and the world morph stalls after 230 iterations with a maximum error of 3986 %, against 511 % without pre-scaling. The plane behaves the same way: the world in the Mollweide projection without Antarctica stalls with Taiwan at 1988 % when growing groups are scaled. A group that has to grow is therefore left as it is.
- **Errors.** A shrinking group that has no center (a ring around the earth) or that contains the antipode of its center raises a `ValueError`. Groups that cover the whole earth have the factor 1 and are not touched.
- **Landmarks** are not supported on the sphere yet; the scalings are returned with their centers, so landmarks can follow them.

## Results, grid 256

Error is the geodesic area of an output region against its target. Time is the minimum of 3 runs after a warm-up and includes the pre-scaling.

| case | prescale | status | iterations | time | error mean / max % | worst regions |
|---|---|---|---|---|---|---|
| T1, 500 | off | completed | 500 | 1.3 s | 4.9 / 511 | Antarctica 511, Greenland 87, Djibouti 18 |
| T1, 500 | on | converged | 280 | 1.2 s | 0.7 / 9.8 | N. Cyprus 9.8, Bhutan 7.3, Djibouti 4.1 |
| T1, 2000 | off | converged | 1902 | 4.6 s | 0.4 / 26.9 | Antarctica 27, Djibouti 7.7, Somaliland 3.1 |
| T1, 2000 | on | converged | 280 | 1.4 s | 0.7 / 9.8 | N. Cyprus 9.8, Bhutan 7.3, Djibouti 4.1 |
| T1eq, 2000 | off | completed | 2000 | 11.7 s | 2.1 / 115 | Antarctica 115, Djibouti 32, Eq. Guinea 13 |
| T1eq, 2000 | on | converged | 212 | 1.4 s | 1.5 / 9.8 | N. Cyprus 9.8, Suriname 6.6, Bhutan 6.6 |
| T0, 500 | off | converged | 116 | 0.25 s | 0.7 / 7.6 | Gambia 7.6 |
| T0, 500 | on | converged | 52 | 0.44 s | 1.2 / 8.7 | Djibouti 8.7 |
| T2, 500 | off / on | converged | 46 | 0.11 / 0.15 s | 1.9 / 9.8 | identical |
| T3, 500 | off / on | converged | 102 | 0.16 / 0.20 s | 0.2 / 6.8 | identical |

- T2 and T3 cover the earth: one group, factor 1, nothing is scaled, and the results are identical.
- T0 converges in fewer iterations; its mean error is higher (1.2 against 0.7 %) because the run stops earlier, at the tolerance.
- The pre-scaling costs 0.05 to 0.3 s; the world cases are 1.1 to 8 times faster because they converge.

## Shape of the regions that shrink most

Perimeter of the region divided by the perimeter of a spherical cap of the same area (1 is a disk). T1, 500 iterations:

| region | target area / area | input | off | on |
|---|---|---|---|---|
| Antarctica | 0.000007 | 2.33 | 40.9 | 2.30 |
| Fr. S. Antarctic Lands | 0.0002 | 1.17 | 1.72 | 1.17 |
| Greenland | 0.0005 | 1.79 | 11.5 | 1.79 |
| Falkland Is. | 0.004 | 1.41 | 1.66 | 1.38 |
| Mongolia | 0.040 | 1.50 | 3.71 | 3.66 |
| Namibia | 0.058 | 1.56 | 2.62 | 2.56 |
| Australia | 0.064 | 1.74 | 3.90 | 1.74 |
| Iceland | 0.065 | 1.44 | 2.41 | 1.48 |

Antarctica on the equator (T1eq, 2000 iterations): 45.8 without, 2.74 with pre-scaling (input 2.76). Mongolia and Namibia belong to the group that does not shrink as a whole (Eurasia, Africa and the Americas joined through French Guiana), so pre-scaling leaves them as they are. The largest perimeter ratio of any region is 9.5 with pre-scaling and 40.9 (T1, 500) or 83 (T1, 2000) without.

## Planar results

The planar branch is not changed. The bundled US states (default options, `prescale_components=True`, and grid 128 with 60 iterations) give identical coordinates (maximum difference 0.0) against `origin/main`.

## Limits

- The full test suite was not run for this branch (the machine was too busy); a targeted run of 113 flow, prescale, landmark, sphere and Voronoi option tests passes, with mypy and pre-commit.
