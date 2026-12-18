---
title: Flow cartogram region areas with compiled code
description: A Python loop in the flow iteration is replaced by the existing ring kernel; about 10 to 14 % shorter runs, identical coordinates.
kind: pr
pr: 335
url: https://github.com/bright-fakl/carto-flow/pull/335
topic: flow cartogram performance
project: carto-flow
branch: perf/serial-area-kernel
base: main
date: 2026-12-18
before: Areas of all regions computed in a Python loop, once per iteration
after: Areas computed by the ring kernel compiled without threads
inputs: 49 US states (grid 512), 3,108 US counties (grid 1024)
---

No figures: the output coordinates are identical (difference 0 on both inputs).

## Run time

Medians of repeated runs that alternate old and new in one process, 2 numba threads.

| Input | Before | After | Saving |
|---|---|---|---|
| 49 states, grid 512 | 0.57 s | 0.51 s | 10 % |
| 3,108 counties, grid 1024 | 6.83 s | 5.89 s | 14 % |

## Area computation alone, per call

| Variant | States | Counties |
|---|---|---|
| Python loop (before) | 0.32 ms | 1.91 ms |
| Compiled, serial (after) | 0.05 ms | 0.30 ms |
| Compiled, parallel, 2 threads (not used) | 0.04 ms | 0.17 ms |

## Code

```python
# geo_utils/geometry.py
_compute_complex_polygon_areas_serial = jit(nopython=True, parallel=False, fastmath=True, cache=True)(
    compute_complex_polygon_areas_numba.py_func
)


def _compute_areas_sequential(self) -> np.ndarray:
    areas = np.zeros(self._n_geometries, dtype=np.float64)
    if len(self.ring_info) > 0:
        areas[self.polygon_indices] = _compute_complex_polygon_areas_serial(self.coords, self.ring_info)
    return areas
```

## Seen while checking

With `validity="repair-quadtree"` on the states, identical runs after other cartograms in the same process ended with
50,860, 50,831 and 50,832 vertices, using the code from before this change. In a fresh process with that run alone,
old and new code gave the same 50,788 vertices and the same coordinates.

## Further candidates, not implemented

Counties run, about 5.9 s after this change; times measured on the single steps.

| Change | Now | Then | Saving | Results |
|---|---|---|---|---|
| Vectorized `shapely.is_empty` in the exact density field | 7.1 ms per call | 0.05 ms | about 0.35 s (6 %) | identical |
| Precomputed k-space factor in the velocity solver | 9.7 ms per call | 2.5 ms | about 0.36 s (6 %) | differ by rounding |
| Move each shared vertex once | 0.67 s per run | about half | about 0.3 s at most (5 %) | identical |
