---
title: 'component_scaling="flow" on flat maps'
description: Plain morph, "prescale" and "flow" on the world, US states, island groups and county sets. "flow" converges where the others stall and keeps islands in shape; on several county sets it changes little or adds invalid polygons.
kind: pr
topic: flow
project: carto-flow
related: flow-combined-prescale-study, flow-component-decisions, component-flow-module-pr
date: 2026-12-14
inputs: world countries, US states, two island country groups, county sets of Hawaii, Alaska, New England, Washington and Oregon, Michigan and Wisconsin, Iowa
pr: 287
url: https://github.com/bright-fakl/carto-flow/pull/287
branch: feat/component-flow-enable
base: main
before: main @ 1356de3
after: feat/component-flow-enable
---

## Change

`MorphOptions(component_scaling="flow")` scales each landmass toward its target area during the morph and moves it as a
whole; the flow moves area within a landmass. The solver input is the ratio form, and every small separate piece is a
component of its own.

## What the figures show

Each row has the input, the plain morph, `"prescale"` and `"flow"`.

- **World:** only `"flow"` converges (512 cells). The plain morph draws Antarctica and Alaska as threads; `"prescale"`
  overlaps components by about 60% of the area and stalls. At 256 cells `"flow"` stalls too, at 15% largest error
  against more than 4000% for the others.
- **US states:** Alaska keeps a compact shape with `"flow"` and `"prescale"`; the plain morph draws it as a thread. The
  two look alike. At 512 cells `"flow"` takes more iterations and leaves one invalid polygon.
- **Island countries and Hawaii:** `"flow"` keeps the shapes about as well as `"prescale"`, and does not stall on South-East
  Asia, where `"prescale"` does.
- **Contiguous states and county sets:** little change. Iowa is one landmass, and all three results are the same.

figure: figures/world.png — World countries at 256 and 512 cells.
figure: figures/us.png — US states with and without Alaska, Hawaii and Puerto Rico.
figure: figures/island_countries.png — Caribbean and South-East Asian countries.
figure: figures/counties_islands.png — Counties of Hawaii (whole and main islands) and boroughs of Alaska.
figure: figures/counties_mainland.png — County sets of New England, Washington and Oregon, Michigan and Wisconsin, Iowa.

## Where it is worse

- Boroughs of Alaska: 8 invalid polygons against 5 with the plain morph; mean error 1.8% against 0.9%.
- Washington and Oregon counties: 2 invalid polygons against 1; mean error 0.77% against 0.57%.
- US states at 512 cells: 1 invalid polygon against 0; mean error 1.29% against 0.68% with `"prescale"`; 268 iterations
  against 101 and 131.
- Mean error above the plain morph on the Caribbean and Hawaii, within the tolerances.
- A region of value 0 enclosed by others (Texas set to 0) does not reach its floor with either the plain morph or
  `"flow"`; both end at 500 iterations. Results are finite.

## Invalid polygons with `validity="repair-crossings"`

At 512 cells with `"flow"`, adding `validity="repair-crossings"` leaves no invalid polygon, with the same status,
iterations and errors: boroughs of Alaska 8 to 0, US states with Alaska 1 to 0, Washington and Oregon counties 2 to 0,
world countries 1 to 0. The plain morph on the Alaska boroughs goes from 5 to 0.

## `validity="repair-quadtree"`

`validity="repair-quadtree"` works with `"flow"`: its mesh is refined by the density of the total motion, the solver
input plus the divergence of the component scaling's field, so it is fine where a landmass grows, shrinks or moves.
Refined by the solver input alone, a landmass of one region left the mesh coarse (US states with Alaska: 1500% largest
area error).

| input, 500 iterations | grid | check | repair-quadtree |
|---|---|---|---|
| US states with AK, HI, PR | 512 | 7.2% | 4.7% |
| South-East Asian countries | 512 | 9.8% | 8.6% |
| world countries | 512 | 9.6% (479 iterations) | 9.3% (536 iterations, limit raised) |
| world countries, 2000 iterations | 256 | stalled, 15% | stalled, 31 to 43% |

Without component scaling the mesh is built from the same array as before; the call that builds it now comes after the
velocity field is computed. Results of the plain morph are bit-identical on the US states and the world.

figure: figures/quadtree.png — Input, check, repair-quadtree and its first mesh, 500 iterations.
On the block of squares the outlines are slightly wavier than with check.

## Landmarks, displacement coordinates and regions without area

figure: figures/grid_landmarks.png — Input, plain morph and "flow" with a 33 by 33 line grid as displacement
coordinates and one landmark in every polygon large enough to see (grid 256). Every landmark stays in its region.

With `"flow"`, a value of 0 converges for a region inside a landmass, a region that is its own landmass, a whole
landmass, a small island and all regions but one. A region drawn as a line is not scaled and converges. A region drawn
as a point stalls, and all values zero gives no meaningful result, as with the plain morph. An empty geometry runs, but
with and without `"flow"` its result differs between runs; `main` does the same with the plain morph.

## The motion is sharp just off the coasts

figure: figures/blend_width.png — Input, plain morph and "flow" at the default blend width and at 3 and 8 times it; a
dense lattice of displacement coordinates, every 12th line drawn.

With "flow" the line grid bends in a narrow band off the coasts. This is the computed motion, not the drawing. On these
inputs the default blend width is at its minimum of 1.5 grid cells, so the landmass motion falls from full to almost
nothing within a few cells. At most 0.02% of the plane is folded. A wider `component_blend_width` widens the band but
does not remove it, and at 8 times the width the area errors are higher on two of the three inputs. Landmarks on land
are not affected; points just off a coast are distorted more than by the plain morph.

## Results

Default options except the grid and `n_iter=2000`. Mean shape: intersection over union of each region's largest polygon
before and after, after the best similarity alignment, averaged over the regions (1: unchanged). Run times were not
measured; each recomputation of the field costs more with `"flow"`.

| input | grid | components | mode | status | it | max error % | mean error % | invalid | overlap % | mean shape | shape below 0.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| World countries | 256 | 37 | plain | stalled | 690 | 4.13e+03 | 7.83 | 3 | 0.001 | 0.568 | 33 |
| World countries | 256 | 37 | prescale | stalled | 150 | 4.9e+03 | 15.4 | 2 | 65 | 0.594 | 29 |
| World countries | 256 | 37 | flow | stalled | 680 | 15.4 | 0.826 | 1 | 4.6e-06 | 0.604 | 23 |
| World countries | 512 | 37 | plain | stalled | 1560 | 831 | 2.55 | 23 | 0.0085 | 0.593 | 26 |
| World countries | 512 | 37 | prescale | stalled | 220 | 4.19e+03 | 11.8 | 1 | 58 | 0.597 | 25 |
| World countries | 512 | 37 | flow | converged | 479 | 9.6 | 0.298 | 1 | 9.8e-06 | 0.618 | 19 |
| US states with Alaska, Hawaii, Puerto Rico | 256 | 17 | plain | converged | 168 | 9.7 | 0.429 | 1 | 0 | 0.668 | 2 |
| US states with Alaska, Hawaii, Puerto Rico | 256 | 17 | prescale | converged | 58 | 5.62 | 1.02 | 0 | 0 | 0.688 | 1 |
| US states with Alaska, Hawaii, Puerto Rico | 256 | 17 | flow | converged | 147 | 4.53 | 0.696 | 0 | 0 | 0.694 | 1 |
| US states with Alaska, Hawaii, Puerto Rico | 512 | 17 | plain | converged | 131 | 9.99 | 1.5 | 0 | 0 | 0.665 | 2 |
| US states with Alaska, Hawaii, Puerto Rico | 512 | 17 | prescale | converged | 101 | 4.99 | 0.679 | 0 | 0 | 0.693 | 1 |
| US states with Alaska, Hawaii, Puerto Rico | 512 | 17 | flow | converged | 268 | 7.24 | 1.29 | 1 | 0 | 0.692 | 1 |
| Contiguous US states | 256 | 2 | plain | converged | 107 | 7.51 | 1.05 | 0 | 0 | 0.676 | 1 |
| Contiguous US states | 256 | 2 | prescale | converged | 107 | 7.51 | 1.05 | 0 | 0 | 0.676 | 1 |
| Contiguous US states | 256 | 2 | flow | converged | 107 | 7.69 | 1.07 | 0 | 0 | 0.676 | 1 |
| Contiguous US states | 512 | 2 | plain | converged | 205 | 9.95 | 0.699 | 0 | 0 | 0.681 | 1 |
| Contiguous US states | 512 | 2 | prescale | converged | 205 | 9.95 | 0.699 | 0 | 0 | 0.681 | 1 |
| Contiguous US states | 512 | 2 | flow | converged | 205 | 9.87 | 0.693 | 0 | 0 | 0.680 | 1 |
| Caribbean countries | 512 | 7 | plain | converged | 34 | 4.21 | 0.975 | 0 | 0 | 0.714 | 1 |
| Caribbean countries | 512 | 7 | prescale | converged | 21 | 9.33 | 2.55 | 0 | 0 | 0.961 | 0 |
| Caribbean countries | 512 | 7 | flow | converged | 76 | 7.63 | 2.56 | 0 | 0 | 0.952 | 0 |
| South-East Asian countries | 512 | 15 | plain | converged | 57 | 6.09 | 1.33 | 0 | 0 | 0.610 | 3 |
| South-East Asian countries | 512 | 15 | prescale | stalled | 110 | 94 | 9.92 | 0 | 4.3 | 0.684 | 3 |
| South-East Asian countries | 512 | 15 | flow | converged | 119 | 9.8 | 1.51 | 0 | 0 | 0.736 | 2 |
| Counties of Hawaii | 256 | 19 | plain | converged | 280 | 9.09 | 3.31 | 1 | 0 | 0.661 | 0 |
| Counties of Hawaii | 256 | 19 | prescale | converged | 16 | 9.66 | 3.75 | 0 | 0.054 | 0.858 | 0 |
| Counties of Hawaii | 256 | 19 | flow | converged | 75 | 9.47 | 4.88 | 0 | 0 | 0.884 | 0 |
| Counties of Hawaii | 512 | 19 | plain | converged | 521 | 9.93 | 2.57 | 1 | 0 | 0.699 | 0 |
| Counties of Hawaii | 512 | 19 | prescale | converged | 9 | 7.79 | 1.98 | 0 | 0.053 | 0.894 | 0 |
| Counties of Hawaii | 512 | 19 | flow | converged | 126 | 7.46 | 4.01 | 0 | 0 | 0.885 | 0 |
| Boroughs of Alaska | 512 | 20 | plain | converged | 297 | 8.72 | 0.885 | 5 | 5.5e-05 | 0.469 | 8 |
| Boroughs of Alaska | 512 | 20 | prescale | converged | 300 | 9.81 | 1.5 | 5 | 5.8e-05 | 0.468 | 9 |
| Boroughs of Alaska | 512 | 20 | flow | converged | 298 | 9.3 | 1.8 | 8 | 0.00019 | 0.477 | 7 |
| Counties of New England | 512 | 4 | plain | converged | 264 | 8.3 | 0.862 | 1 | 1.7e-05 | 0.555 | 13 |
| Counties of New England | 512 | 4 | prescale | converged | 264 | 8.39 | 0.845 | 1 | 1.5e-05 | 0.557 | 12 |
| Counties of New England | 512 | 4 | flow | converged | 264 | 8.53 | 0.668 | 1 | 2.3e-05 | 0.558 | 11 |
| Counties of Washington and Oregon | 512 | 3 | plain | converged | 361 | 9.31 | 0.571 | 1 | 1.9e-06 | 0.439 | 32 |
| Counties of Washington and Oregon | 512 | 3 | prescale | converged | 361 | 9.32 | 0.587 | 1 | 1.9e-06 | 0.439 | 32 |
| Counties of Washington and Oregon | 512 | 3 | flow | converged | 362 | 9.28 | 0.773 | 2 | 2.1e-06 | 0.437 | 31 |
| Counties of Michigan and Wisconsin | 512 | 5 | plain | converged | 275 | 9.81 | 2.96 | 1 | 0 | 0.573 | 27 |
| Counties of Michigan and Wisconsin | 512 | 5 | prescale | stalled | 290 | 105 | 2.49 | 2 | 0.35 | 0.580 | 25 |
| Counties of Michigan and Wisconsin | 512 | 5 | flow | converged | 304 | 9 | 1.44 | 0 | 0 | 0.582 | 30 |
| Counties of Iowa (one landmass) | 512 | 1 | plain | converged | 200 | 9.47 | 1.57 | 0 | 0 | 0.589 | 15 |
| Counties of Iowa (one landmass) | 512 | 1 | prescale | converged | 200 | 9.47 | 1.57 | 0 | 0 | 0.589 | 15 |
| Counties of Iowa (one landmass) | 512 | 1 | flow | converged | 200 | 9.47 | 1.57 | 0 | 0 | 0.589 | 15 |

## Not covered

The sphere, ladders of grids and the velocity and density modifiers come in later pull requests and raise an error. The
counties of the whole contiguous US were not run; they do not converge with or without component scaling.

## Method

`run.py` in this folder: `python run.py run world us ...`, then `python run.py figures`. It uses the library only.
