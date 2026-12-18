---
title: Less work per flow iteration outside the FFT
description: A precomputed factor in the velocity solver and one Shapely call for empty geometries; about 7 % shorter runs, results differ by rounding.
kind: pr
pr: 336
url: https://github.com/bright-fakl/carto-flow/pull/336
topic: flow cartogram performance
project: carto-flow
branch: perf/flow-field-steps
base: main
date: 2026-12-18
before: Velocity factor recomputed every iteration; emptiness checked one geometry at a time
after: Factor computed once per grid; one shapely.is_empty call
inputs: 49 US states (grid 512), 3,108 US counties (grid 1024)
---

No figures: coordinates differ from before by at most 25 nm.

## Run time and results

Medians of repeated runs that alternate old and new in one process, 2 numba threads.

| Input | Before | After | Saving | Max coordinate difference | Best iteration |
|---|---|---|---|---|---|
| 49 states, grid 512 | 0.69 s | 0.64 s | 7 % | 3.3e-9 m | 214 and 214 |
| 3,108 counties, grid 1024 | 7.53 s | 6.96 s | 7 % | 2.5e-8 m | 500 and 500 |

The velocity solver is also used elsewhere, on the states:

| Use | Max coordinate difference |
|---|---|
| Voronoi cartogram, raster backend, resolution 256 | 0 |
| Symbol cartogram, `flow_density` layout | 3.7e-9 m |

## Code

```python
# velocity.py, once per grid
self._to_vx_hat = -1j * self.Kx / self.denom
self._to_vy_hat = -1j * self.Ky / self.denom

# each iteration
np.multiply(self.rho_hat, self._to_vx_hat, out=self.vx_hat)
np.multiply(self.rho_hat, self._to_vy_hat, out=self.vy_hat)
```

```python
# density.py
valid = ~shapely.is_empty(np.asarray(list(geometries), dtype=object)) & (areas > 0)
```

## Saving against the estimate

The two steps measured on their own took 7.1 ms (now 0.05 ms) and 9.7 ms (2.5 ms in a standalone timing) per call,
which suggested about 12 % on the counties. Full runs show 7 %.

The saving is separate from that of PR 335 (region areas with compiled code).
