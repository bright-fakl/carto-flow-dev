---
pr: 393
kind: pr
title: "Remove the distance gate of the packing topology force"
description: The gate never closes, so the force now acts on every pair of neighbors and topology_gate_distance is removed (breaking, 3.0.0). Flat results change little, except a higher bearing error for Europe; the sphere results move in both directions.
url: https://github.com/bright-fakl/carto-flow/pull/393
topic: symbol
project: carto-flow
issue: 358
branch: fix/packing-remove-gate
base: main
date: 2026-12-22
before: origin/main @ 34ad6f6
after: fix/packing-remove-gate @ 0348138
inputs: US states (census population, without Alaska, Hawaii and Puerto Rico), Europe without Russia and Africa (Natural Earth, population), the world on the sphere; all bundled.
---

## What changes

The topology force of the packing layout turns each pair of neighbors back towards its original direction. It was
reduced by a factor that depended on the gap between the two symbols, `topology_gate_distance`. The factor and the option
are removed: the force has its full strength at any distance. Passing `topology_gate_distance` raises `TypeError`.

## Metrics

Bearing error: mean angle between the original and the final direction of input neighbors. Touching: share of neighbor
pairs with a gap below a tenth of the sum of their radii. No run has overlapping symbols.

| Case | Pairs | Bearing error (deg), before -> after | Touching, before -> after |
|---|---|---|---|
| US states | 107 | 14.2 -> 14.2 | 56% -> 54% |
| Europe | 71 | 9.4 -> 11.1 | 68% -> 69% |
| Africa | 109 | 16.1 -> 16.2 | 51% -> 51% |
| World, sphere | 310 | 16.4 -> 17.2 | 59% -> 56% |
| US states, squares | 107 | 15.7 -> 15.6 | 51% -> 51% |
| Europe, squares | 71 | 11.3 -> 10.9 | 70% -> 65% |

Europe with circles has a bearing error 1.7 degrees higher. Europe with squares has 5 points fewer pairs touching.

## Figures

Each figure shows the input outlines, the result of origin/main and the result without the gate. The thin gray lines in
the results are the input outlines.

![US states](states.png)

![Europe](europe.png)

![Africa](africa.png)

![US states with squares](states_square.png)

![Europe with squares](europe_square.png)

## Sphere

![World on the sphere](world_sphere.png)

The map is drawn in Equal Earth. Both before and after, the symbols gather around Asia and the symbols of the Americas
are far from their countries (the United States covers the north pole, the band at the top). The gate does not cause
this. With population, the sphere result is slightly worse without the gate: 0.8 degrees more bearing error and 3 points
fewer pairs touching.

Further sphere runs on the same 177 countries, with other values:

| Values | Bearing error (deg), before -> after | Touching, before -> after |
|---|---|---|
| all equal | 35.3 -> 35.9 | 41% -> 42% |
| lognormal, sigma 1, three draws | 35.9, 36.1, 32.7 -> 33.6, 36.9, 32.8 | 41%, 41%, 43% -> 40%, 38%, 46% |
| lognormal, sigma 2, three draws | 30.2, 35.9, 28.6 -> 32.4, 30.6, 28.8 | 38%, 40%, 41% -> 34%, 35%, 40% |
| population, compactness=0 | 15.7 -> 16.8 | 53% -> 53% |

The changes go in both directions and are no consistent improvement or loss.
