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

Cells that came from `ExactBackend` change:

| US states | Largest point move | Median point move | Largest cell difference |
|---|---|---|---|
| plain cells | 6 km | 1 km | 3 % |
| after `premorph`, equal values | 250 km | 104 km | 113 % |
| after `premorph` by population | 514 km | 240 km | 189 % |

Two things differ for these runs. `ExactBackend` stepped past the centroid of each cell (over-relaxation), and it had no anchor after `premorph`; plain cells now take plain steps and are anchored like all other cells. With the overshoot turned off before the change and the anchor turned off after it, all three runs give the same positions. The overshoot alone accounts for a large part of the difference after `premorph`: with `generator_anchor=0` the cells still differ.

## Plain cells

![Plain cells](plain.png)

## Plain cells after premorph, equal values

![Plain cells after premorph](premorph.png)

## Plain cells after premorph by population

![Plain cells after premorph by population](premorph-weighted.png)

Plain cells do not control areas, so the errors against the population targets are large in both: the mean is 194 % before and 122 % after. Before, such a run warned that `ExactBackend` ignores weights and was reported as not converged; now it is converged, without a warning, and `area_errors` states the errors.
