---
title: Boundary spikes of the Voronoi elastic boundary
description: The default ElasticBoundary turns the outline of the US states into long spikes; settings, sensitivity and likely cause.
kind: study
status: led-to
topic: voronoi
project: carto-flow
date: 2026-12-24
inputs: carto-flow main after pull request 429; bundled US states
related: voronoi-elastic-share
closed: 2026-12-26 18:20
---

## Figure

![Input outline, result and zoom on the base of the spikes](voronoi-elastic-spikes.png)

## Findings

With an unweighted run on the US states, the default `ElasticBoundary()` (strength 0.3) turns the outline into thin spikes that reach farther than the width of the map. They grow with the number of iterations.

```python
import numpy as np, shapely
import carto_flow.data as data
import carto_flow.voronoi_cartogram as vor

us = data.load_us_census(population=True)  # 49 states
input_outline = shapely.union_all(us.geometry.values)
width = input_outline.bounds[2] - input_outline.bounds[0]

r = vor.create_voronoi_cartogram(
    us,
    backend=vor.RasterBackend(resolution=300, boundary=vor.ElasticBoundary()),
    options=vor.VoronoiOptions(n_iter=200),
)
outline = shapely.union_all(shapely.set_precision(np.asarray(r.cells), 1.0))
points = shapely.points(shapely.get_coordinates(outline))
print(shapely.distance(input_outline, points).max() / width)  # 1.51
print(outline.length / input_outline.length)                  # 3.8
```

The two numbers are the largest distance of the result's outline from the input outline, as a share of the map width (151 %), and the outline length relative to the input (3.8 times).

**By setting** (49 states, unweighted, strength 0.3, resolution 300, 200 iterations unless stated):

| Setting | Farthest point from input | Outline length | Appearance |
|---|---|---|---|
| 10 iterations | 8 % | 1.06 x | jagged notches |
| 50 iterations | 9 % | 1.3 x | first spikes |
| 100 iterations | 24 % | 2.0 x | long spikes |
| 200 iterations | 151 % | 3.8 x | spikes across and beyond the map |
| 300 iterations | 493 % | 6.8 x | or `GEOSException`, see below |
| resolution 150 / 600 | 11 % / 11 % | 1.7 x / 2.2 x | deep wedges and spikes |
| strength 0.05 | 6 % | 1.1 x | long straight edges and notches |
| strength 0.1 | 8 % | 1.2 x | same, some slivers |
| strength 0.2 | 7 % | 1.4 x | wedges; 11 % and 1.8 x at 300 iterations |
| weighted by population | 10 % | 1.4 x | jagged, short spikes |
| rigid boundary | 0 % | 1.0 x | unchanged |

Part of the distance at small strengths is the intended deformation of the outline.

Other data: the countries of Africa (equal-area projection) at strength 0.3 give a ragged outline, 2 times the input length, without extreme spikes. A 7 x 7 grid of squares is unaffected.

**Crash.** With 300 iterations the same call raised `GEOSException: IllegalArgumentException: Overlay input is mixed-dimension` from `make_valid` (`voronoi_cartogram/fields/_raster.py:561`) in 5 of 7 runs. The other 2 returned a result. Calls within one process repeat exactly; the outcome differs between processes.

**Sensitivity.** Changing the input coordinates by a relative 1e-15 moves generators by at most 4 km and the outline by 1 % at 200 iterations, but by 342 km and 98 % (area of the symmetric difference) at 250 iterations.

**Expected.** A smooth outline. The docstring (`voronoi_cartogram/backends.py:159`) and `docs/explanations/voronoi-cartogram-algorithm.md:305` say that 0.02 to 0.05 "gives a smooth outline". They do not say that the default, 0.3, is far outside that range or that the result degrades with more iterations. No existing issue describes this.

**Likely cause** (tested by patching the run):

1. *The boundary rings are never refined.* `_init_elastic_state` simplifies the outline and adds vertices only once, and only if `min_boundary_points` is set (`_raster.py:278-283`). `_deform_boundary` then moves those vertices (`_raster.py:476`). Parts that stretch get no new vertices to follow the flow and become long straight edges and spikes. Segmenting the rings to one grid cell after each iteration removes the spikes (farthest point 9 % at 200 and 12 % at 300 iterations). `min_boundary_points=20000`, applied once, removes most of them.
2. *Vertices outside the grid are extrapolated.* The displacement kernel clamps the cell index but not the interpolation weights (`flow_cartogram/displacement.py:125-134`). A vertex that leaves the grid gets a velocity far above the normalized maximum: up to 7.6 times at 200 iterations, and more than 1e16 times at 300, with 680 vertices outside. Clamping reduces the farthest point from 151 % to 83 % at 200 iterations, so it amplifies the spikes but does not cause them.
3. *The step does not shrink.* The velocity is scaled to a maximum of 1 in every iteration (`_raster.py:471`), so the fastest vertex always moves `strength * cell_radius` (about 120 km, 4 grid cells, at the default) however close the run is to its target. The internal setting `step_scale=0.25` removes most spikes (6 %, 1.2 to 1.4 x).

Even with the rings refined, strength 0.3 leaves lobes separated by deep, narrow folds. A fix probably needs resampling of the rings, clamping in the kernel, and a smaller or decaying step or a smaller default strength.
