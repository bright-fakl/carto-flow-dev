---
title: "Equal vertex sets of sphere flow cartogram states (issue 410)"
description: Why linear interpolation raises for a flow cartogram on the sphere, a second silent defect in chained morphs, and the design options with measurements. No pull request yet.
kind: study
url: https://bright-fakl.github.io/carto-flow-dev/sphere-equal-vertices/
topic: flow
project: carto-flow
date: 2026-12-23
---

World countries (176 regions, `pop_est`), `projection="sphere"`, defaults unless stated.

## Causes

1. **Returned geometries (longitude, latitude)** have different numbers of vertices in all 176 regions (45,480 unmorphed, 47,776 morphed). The conversion adds vertices along each edge according to its length in that state.
2. **The animation** interpolates in the computed plane, where the unmorphed and morphed states have 14,165 and 14,162 vertices. The only difference is Antarctica, which shrinks to a sliver and stops going around the South Pole, so it loses the three vertices of its closure along the pole. This alone raises the `ValueError`.
3. **Chained morphs, found during this study.** Reading the geometries of one morph into the next can move the first vertex of a ring. The vertex counts stay equal, so linear interpolation gives wrong frames without an error. After two morphs of 60 iterations, 20 rings are affected between the two results; with 300 iterations, 131.

## Chained morphs, before and after

Africa, without Antarctica (which would raise, see cause 2). The third panel is the current library; the fourth has the ring start kept. The geometries of the states are the same (relative area difference below 1e-12); only the vertex order differs. This fix is committed on a local branch and not pushed.

![input, after morph 1, current halfway frame, halfway frame with the ring start kept](chain.png)

## Closing rings per frame (prototype)

For a region that starts or stops going around a pole, no interpolation of the closed plane polygons is correct: the closure runs once around the globe. Interpolating the boundary vertices only and closing every frame gives these frames. The first panel is the input.

![input and three frames of Antarctica closed per frame](frames.png)

The prototype still has one invalid polygon at t = 0.5 and two at t = 1 (the morphed state itself has collapsed slivers).

## Options for the returned geometries

| | Current | A: add vertices to the input | B: fixed number of vertices per input edge at conversion |
|---|---|---|---|
| Vertices in the computation | 14,165 | 45,476 | 14,165 |
| Returned, unmorphed / morphed | 45,480 / 47,776 | 45,480 / 43,907 | 45,480 / 44,552 |
| Regions whose returned counts differ | 176 | 4 | 4 |
| Morph time, 300 iterations | 0.5 s | 1.4 s | unchanged |
| Mean area error | 5.87 % | 5.84 % | 5.87 % |
| Area difference to current, morphed (median / max) | | 0.063 % / 1.69 % | 0.001 % / 0.07 % |
| Longest returned edge, morphed | 384 km | 385 km | 384 km |
| Linear animation | raises | raises | raises (cause 2 is separate) |

The regions that still differ under B are Russia, Greenland, New Zealand and Antarctica: a region cut at longitude 180 or closed around a pole in one state and not in another has other vertices in longitude and latitude. No option removes that. A is what a flat projection does.

## Recommendation

1. Keep the first vertex of each ring (cause 3). No design choice; ready on the local branch.
2. In the animations of sphere cartograms, interpolate the boundary vertices and close each frame (cause 2). Results do not change. Rings around a pole also need one fixed first vertex across states.
3. Use B for the returned geometries (cause 1), if equal vertex sets of exported results are wanted. Exports of morphed states change slightly; the computation does not. Document the cuts at longitude 180 and the poles as the remaining exception.
