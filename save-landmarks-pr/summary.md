---
title: "Landmarks and displacement coordinates in Cartogram.save"
description: A saved and reloaded flow cartogram keeps its landmarks and displacement coordinates.
kind: pr
pr: 315
url: https://github.com/bright-fakl/carto-flow/pull/315
topic: serialization
project: carto-flow
branch: feat/save-landmarks
base: main
date: 2026-12-15
before: get_landmarks() and get_coords() return None after Cartogram.load.
after: Both return what they returned before the save, including with uniform=True.
inputs: Two adjacent squares with point landmarks and displacement coordinates, on the plane and on the sphere.
---

No cartogram results change, so there are no figures.

After `cartogram.save(path)` and `Cartogram.load(path)`:

| call | plane, before | plane, after | sphere, before | sphere, after |
|---|---|---|---|---|
| `get_landmarks()` | None | same as before the save | None | same as before the save |
| `get_coords()` (points, grid, mesh) | None | same as before the save | None | same as before the save |
| `get_landmarks(uniform=True)` | None | same as before the save | not supported | not supported |
| `get_coords(uniform=True)` | None | same as before the save | not supported | not supported |

The PR also accepts landmarks given as a `GeoSeries` with `projection="sphere"`, which raised `KeyError: None`.

Files saved before load as they did. Closes issue 273.
