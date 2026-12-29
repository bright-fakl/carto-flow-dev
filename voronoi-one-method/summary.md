---
title: "Voronoi cartogram: one method with plain settings"
description: The backends are removed; only cells that came from ExactBackend change.
kind: pr
pr: 531
url: https://github.com/bright-fakl/carto-flow/pull/531
topic: voronoi-flat
project: carto-flow
branch: feat/voronoi-one-method
base: main
date: 2026-12-28
before: plain.png
after: plain.png
inputs: US states
---

## Cause

Users chose one of three backend classes and then set options on it. The two flat-map backends computed cells the same way, so their names no longer described a difference, and several settings had no effect.

## Change

`backend=`, `RasterBackend`, `ExactBackend` and `SphereBackend` are removed. The two flat engines are one relaxation loop in which only the cell rule differs: solved power offsets (areas controlled) or zero offsets (plain cells). The elastic outline is a separate part. Internal tuning settings and boundary snapping are removed. Code that names a backend or removed class gets an error that names the replacement.

## Settings

| What you want | Before | After |
|---|---|---|
| Equal areas | default | default |
| Areas by a value | `weights="Population"` | `weights="Population"` |
| Plain Voronoi cells | `backend=ExactBackend()` | `area_control=False` |
| Elastic outline | `backend=RasterBackend(boundary=ElasticBoundary(strength=0.5))` | `elasticity=0.5` |
| Sphere | `projection="sphere"`, `SphereBackend(...)` | `projection="sphere"` |
| Keep points near their start | `RasterBackend(generator_anchor=0.5)` | `VoronoiOptions(generator_anchor=0.5)` |
| Keep neighbors together | `RasterBackend(adjacency_spring=0.1)` | `VoronoiOptions(adjacency_spring=0.1)` |
| Keep groups together | `RasterBackend(intra_group_spring=0.5)` | `VoronoiOptions(intra_group_spring=0.5)` |
| Grid of the elastic outline | `RasterBackend(resolution=300)` | `VoronoiOptions(grid_resolution=300)` |

`weights` with `area_control=False` raise an error unless `premorph` or `prescale_components` uses them. Plain cells on the sphere raise an error.

## Results

Positions, cells, area errors and metrics on the US states are identical (bit for bit) before and after for: equal areas, weighted, plain (`area_equalizer_rate=0`), elastic (also weighted, plain, in a bounding box, after `premorph`), topology repair (also weighted), springs (also weighted), anchor, `premorph`, circle outline, `prescale_components`, simplified outline with history, sphere, sphere weighted, sphere with anchor and sphere with `premorph`. Saved results load unchanged.

Cells that came from `ExactBackend` change. How evenly the cells are sized (spread is the standard deviation of the cell areas over their mean; smallest and largest cell relative to the mean):

| US states, plain cells | Before: spread, smallest, largest | After: spread, smallest, largest |
|---|---|---|
| no `premorph` | 15 %, 0.53, 1.25 | 16 %, 0.53, 1.25 |
| after `premorph`, equal values | 9 %, 0.63, 1.16 | 9 %, 0.64, 1.21 |
| after `premorph` by population | 10 %, 0.72, 1.34 | 11 %, 0.70, 1.25 |

How far points and cells move from the `ExactBackend` result (cell difference is the area in one cell but not the other, over the area before):

| US states, plain cells | Point move: median, largest | Cell difference: median, largest |
|---|---|---|
| no `premorph` | 1 km, 6 km | 1 %, 3 % |
| after `premorph`, equal values | 9 km, 276 km | 5 %, 145 % |
| after `premorph` by population | 69 km, 701 km | 38 %, 207 % |

What still differs: `ExactBackend` stepped past the centroid of each cell (over-relaxation), and plain cells now take plain steps. Neither run has an anchor. From the morphed starting positions the two step rules settle in different arrangements: the sizes are about as even, but cells sit in other places, and a few neighbors swap. With the overshoot turned off before the change, all three runs give the same positions as after it.

After a `premorph`, the default anchor (0.25) applies only with `area_control=True`. Plain cells have no anchor unless `generator_anchor` is set, because relaxation is all that spaces them evenly and an anchor stops it short.

## Plain cells

![Plain cells](plain.png)

## Plain cells after premorph, equal values

![Plain cells after premorph](premorph.png)

## Plain cells after premorph by population

![Plain cells after premorph by population](premorph-weighted.png)

Plain cells do not control areas, so the errors against the population targets are large in both: the mean is 194 % before and 185 % after. Before, such a run warned that `ExactBackend` ignores weights and was reported as not converged; now it is converged, without a warning, and `area_errors` states the errors.
