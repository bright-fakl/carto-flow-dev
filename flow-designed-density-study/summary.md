---
title: "Designed density in the flow morph, against blended scaling fields"
description: Two ways to make the flow cartogram scale groups of regions instead of drawing them into threads. Blended scaling fields (the flow-based pre-scaling) keep shapes on real maps. A designed water density, fed to the existing solver during the morph, keeps outlines on simple test shapes but fails on the world and US maps. Look at the shape panels and at Alaska through the morph.
kind: exploration
topic: flow
project: carto-flow
issue: 135, 272
related: flow-prescale-study
date: 2026-12-12 07:00
after: scratch prototype (designed_density.py, through MorphOptions(density_mod=...)) on carto-flow main; the library is unchanged
inputs: load_world() in Mollweide and load_us_census(contiguous_only=False) in US National Atlas Equal Area, prepared as in flow-prescale-study; three synthetic cases. MorphOptions defaults except n_iter=3000 for every variant.
status: led-to
closed: 2026-12-22 00:01
---

## Question

Can the velocity field be made to scale a group of regions uniformly, either by blending the fields that produce
scaling, or by choosing a density that makes the existing solver produce them?

## The two approaches

- **Blended scaling fields** (the prototype of `flow-prescale-study`): a pre-scaling phase before the morph. Every
  group of touching regions moves as one, by a scaling and a drift; points in the water take a distance-weighted
  blend. The normal morph runs afterwards.
- **Designed density** (new): inside the morph. The velocity potential on a body (connected land on the grid) is set
  to pure scaling plus drift plus an internal part with no flow through the coast, so borders inside the body still
  move. The water potential is solved for, and its Laplacian is the density handed to the unchanged FFT solver.

For the test case, a 3:1 ellipse of uniform density, the designed density makes the FFT solver shrink both axes at
the same rate (0.250 and 0.251, wanted 0.25).

The designed-density prototype needed three additions to work on test shapes: a strip of two water cells that
moves with its body (without it the coast points near the tips mix land and water velocities and the outline
breaks), diagonal links between cells that touch at a corner (without them a solve is singular), and letting the
smaller of two bodies closer than six cells morph freely.

## Results

| | normal morph | blended (pre-scaling) | designed density | both |
|---|---|---|---|---|
| US: max area error / iterations | 10% / 168 | 6% / 58 | 9% / 298 | 9% / 187 |
| US: invalid polygons | 1 | 0 | 7 | 8 |
| World: status | stalled | converged | stalled | stalled |
| World: max area error | 4129% | 10% | 2890% | 239% |
| World: invalid polygons | 3 | 0 | 13 | 14 |
| World: seconds | 0.6 | 13 | 12 | 28 |

- **Test shapes:** the designed density keeps the outline of a shrinking ellipse, also when it consists of two
  regions, in which case only the border between them moves.
- **Real maps:** the designed density leaves spikes along detailed coasts, draws Alaska, Antarctica and Greenland
  into threads, and stalls on the world.
- **Blended scaling** is the only variant that converges on the world map and leaves no invalid polygon.

## Why the designed density fails on real maps

It acts on grid cells. A part of a coast that is narrower than a cell (the Alaska panhandle and the Aleutian
peninsula as they shrink) is not seen as part of the body, moves with the water field and is stretched. Alaska's
mainland keeps its shape down to about half its area and then turns into threads; `alaska_progress.png` shows this
both for Alaska with one far region and for the full US map. A body that shrinks to a few percent of its area needs
a grid several times finer than the default. The blended scaling moves the polygon vertices directly and does not
depend on the grid.

## Why it is slower

Every step is sized by the fastest velocity anywhere on the grid, and the designed layer just offshore creates
fast spots (about three times the speed on land for two close shapes). Each density update also needs a sparse
solve.

## Recommendation

Implement the pre-scaling with blended scaling fields, as recommended in `flow-prescale-study`. Do not pursue the
designed density. Neither approach prevents thinning of a region inside a large group (Russia, Canada): the
pre-scaling acts on whole groups, and the designed density distorts them in other ways.

## Limits

- One prototype of the designed density, with fixed settings. A finer or adaptive grid and a smoothed coastal layer
  were not tried.
- Flat maps only.
- Times are single runs.

figure: synthetic.png — Test shapes: input, pre-scaling alone (a group of regions scales as one), and the four morph results.
figure: fields.png — Velocity of the normal solver, of the blended scaling fields (without the contact rule) and of the designed density.
figure: densities.png — The density of the input and the designed density.
figure: world_overview.png — World, the four variants.
figure: world_shapes.png — World: large regions, equal area and rotated to fit the input (gray).
figure: us_overview.png — US states, the four variants.
figure: us_shapes.png — US: large states, equal area and rotated to fit the input (gray).
figure: alaska_progress.png — Alaska's mainland through the morph with the designed density.
