---
title: Component scaling field and fit on the sphere, not yet used
description: Step 14 of the component scaling plan. The sphere version of the "flow" field, with a correction to the prototype's growth rate.
kind: pr
pr: 296
url: https://github.com/bright-fakl/carto-flow/pull/296
topic: flow
project: carto-flow
branch: feat/sphere-component-flow
base: main
date: 2026-12-15 02:00
before: main @ 62a4c56
after: feat/sphere-component-flow @ e9b4c37
inputs: world countries, contiguous US states
---

## Change

`SphereComponentFlow` gives the solver input and velocity field of `component_scaling="flow"` for regions on the sphere.
The morph does not use it yet. For these maps a script (`sphere_field.py`) puts it into the sphere morph the way step 15
will.

## The prototype's growth rate was twice the intended one

The plan's "even stretching" is described as growing a landmass at about the same rate as the target. The prototype's
factor was `2 / m` (`m`: mean cosine of the angle from the center) where `1 / m` is right, so landmasses expanded at
`2 d` for a size change `d`, against `d` for the flow's own field. The class uses `1 / m`.

## Maps

World, 512 cells, whole map and the area around the Bering Strait:

![world](world.png)

Contiguous US states, 256 cells:

![us](us.png)

| input, grid | field | iterations | max error | mean log error | invalid polygons |
|---|---|---|---|---|---|
| contiguous US, 256 | none (plain) | 126 | 4.2 % | 0.016 | 0 |
| contiguous US, 256 | this class | 123 | 8.9 % | 0.016 | 0 |
| contiguous US, 256 | twice the rate | 210 | 9.1 % | 0.046 | 1 |
| world, 256 | none (plain) | 2000, not converged | 20.7 % | 0.022 | 3 |
| world, 256 | this class | 351 | 9.8 % | 0.034 | 2 |
| world, 512 | none (plain) | 1044 | 10.0 % | 0.002 | 2 |
| world, 512 | this class | 442 | 9.6 % | 0.014 | 1 |
| world, 512 | twice the rate | 499 | 9.8 % | 0.015 | 1 |

The morph stops when the maximum error is within tolerance, so a run that stops earlier keeps a larger mean error.

- On the world map Australia and South America keep more of their shape with the field than with the plain morph.
- Russia's eastern cape ends near longitude 200, as with the blend rule in the
  [Bering Strait analysis](../flow-bering-thread/); no thread reaches on toward Alaska.
- On the contiguous US, one large landmass, the map with the field looks much like the plain one.
- The field takes 18 of 20 seconds on the world at 512 cells, about 40 ms per iteration.
