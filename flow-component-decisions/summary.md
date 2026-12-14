---
title: Two decisions before component scaling "flow"
description: Solver input (log or ratio) and the rule for small separate pieces, compared on the sphere and on flat maps. Choose one of each; neither removes the thread across the Bering Strait.
kind: exploration
topic: flow
project: carto-flow
related: flow-combined-prescale-study, component-flow-module-pr
date: 2026-12-14 09:00
inputs: world, US states, county sets, island groups and test shapes; sphere and flat runs at 256 and 512 cells
status: led-to
closed: 2026-12-14 02:14
---

## Decided

2026-12-14: both recommendations are adopted.

## Recommendation

1. **Solver input: ratio**, `target / area / exp(share) - 1`. On the sphere it converges wherever the log input does,
   and also on the two cases where the log input has trouble.
2. **Small pieces: each is a component of its own.** It ends the stalls of attaching them at any distance and needs no
   new length.

## Decision 1: solver input, on the sphere

Largest area error and mean shape (1 = unchanged).

| case | plain | log | ratio |
|---|---|---|---|
| world, 512 | 10.0%, .608 | 7.2%, .634 | 9.5%, .636 |
| world, 256 | 20.7%, not converged, .597 | 9.8%, .626 | 9.6%, .625 |
| US states, 512 / 256 | .668 / .648 | .684 / .669 | .694 / .687 |
| Alaska boroughs, 512 | 10%, .472 | stalled 54%, .296 | 9.8%, .432 |
| Caribbean / South-East Asia | .733 / .607 | .841 / .702 | .839 / .722 |
| region with value 0 | 8.5%, .710 | 2000 iterations, .595, 1 invalid | 98 iterations, .712 |

figure: figures/input_world.png — World.
figure: figures/input_us.png — US states.
figure: figures/input_regions.png — Alaska boroughs and island groups.
figure: figures/input_shapes.png — Test shapes.
figure: figures/input_counties.png — County sets, which do not converge with any input.

## Decision 2: small separate pieces

"attach" is what the library's components do now: the piece joins the component of its region's largest polygon.

| case | attach | own component | within 0.08 or 0.163 sqrt(A) |
|---|---|---|---|
| Hawaii counties, 256 / 512 | stalled 511% / 565% | converged | as own |
| world flat, 256, ratio | stalled 24% | stalled 15% | stalled 12% |
| world flat 512, world sphere, US states | converged | converged, same shapes | same |
| square with a far small square | 149 to 374 iterations, up to 1 invalid | 25 to 84 iterations, 0 invalid | as own |
| Caribbean, South-East Asia, New England, Washington and Oregon | identical | identical | identical |

Costs of "own component":

- Far islets stay about where they are while the mainland grows.
- Alaska boroughs go from 6 to 8 invalid polygons.
- On the sphere at 512 cells, one Russian piece drifts farther from Russia.

figure: figures/islands_hawaii.png — Hawaii counties.
figure: figures/islands_world_flat.png — World, flat.
figure: figures/islands_world_sphere.png — World, sphere.
figure: figures/islands_us.png — US states.
figure: figures/islands_groups.png — Island groups.
figure: figures/islands_counties.png — County sets.
figure: figures/islands_synthetic.png — A small square at a distance.

## The thread across the Bering Strait

No variant removes it. St. Lawrence Island is close enough to Alaska to be linked to it, so the rule for small pieces
does not reach it. The thread also stays when the island is removed from the input, which contradicts test 68 of the
[combined study](../flow-combined-prescale-study/) under the current settings. Plain sphere mode does not draw it. The
cause was not traced.

figure: figures/bering.png — The strait under each variant.

## Method

Flat runs use the module of plan step 8 in the morph loop; sphere runs use the sphere prototype. At most 2000
iterations. The scripts are in this folder and use those of `flow-prescale-study` and `flow-combined-prescale-study`.
