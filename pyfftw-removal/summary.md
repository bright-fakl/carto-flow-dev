---
title: scipy.fft replaces pyFFTW
description: The pyfftw dependency is removed. Flow results are equal to rounding; repeated large single-thread runs are up to about 15 % slower.
kind: pr
pr: 436
url: https://github.com/bright-fakl/carto-flow/pull/436
topic: flow, infra
project: carto-flow
branch: feat/scipy-fft
base: main
date: 2026-12-24
related: pyfftw-to-scipy
inputs: carto-flow main at 5a4c2ef; bundled contiguous US states with population
---

## Change

- `pyfftw` is removed from the dependencies and the lock file. The default install no longer includes FFTW, which is
  GPL-licensed.
- The velocity solve uses `scipy.fft`. `VelocityComputerFFTW` is renamed to `VelocityComputer`. The old name was
  exported by `flow_cartogram.velocity` and listed in the reference pages, so it stays as an alias.
- `MorphOptions.parallel_fft` is the `workers` argument of `scipy.fft`. A value above 1 on a machine with one processor
  gave a thread count of 0, which `scipy.fft` rejects; the count is now at least 1.
- The symbol flow layout passes no thread count and now uses 1 thread (before: all processors but one).
- The Voronoi raster field with elastic boundary uses 1 thread, as before, and no longer falls back silently to the
  NumPy solve if the velocity computer cannot be built.

```python
options = MorphOptions(parallel_fft=2)  # helps on large grids
result = create_flow_cartogram(gdf, "Population", options=options)
```

## Run times

Not measured again. The figures are those of [pyfftw-to-scipy](../pyfftw-to-scipy/), measured with a scratch patch
whose solve is the one of this change.

- A first run in a new process is usually faster.
- Repeated large runs in one process with 1 thread are up to about 15 % slower (world countries, grid 1024, solve every
  step: 29.0 s against 25.1 s).
- With `parallel_fft=2` scipy was faster than pyFFTW on the large cases (counties 2048: 13.3 s; counties 1024: 5.2 s).
  On small grids 2 threads can be slower than 1. More than 2 threads were not measured.

## Before and after

Largest Hausdorff distance between a region before and after, relative to the map width.

Flow cartogram, grid 256: 6e-16.

![Flow cartogram: input, pyFFTW, scipy.fft](flow.png)

Voronoi raster field with `ElasticBoundary(strength=0.02)` and `adjacency_spring=0.2`, resolution 256: 3e-14.

![Voronoi cartogram: input, pyFFTW, scipy.fft](voronoi.png)

Long elastic-boundary runs can be sensitive to rounding. With the default `ElasticBoundary()`, resolution 300 and 200
iterations, unweighted, the two libraries differed by 3e-3 of the map width, and the boundary had long spikes with
both. See [pyfftw-to-scipy](../pyfftw-to-scipy/) for the comparison against noise added to the pyFFTW input.

The script is [figures.py](figures.py).

## Verification

- With the import of `pyfftw` blocked: the flow, history, Voronoi, symbol flow density, symbol sphere and landmark,
  magnitude, zero-value and public-name tests, and the docstring examples of `flow_cartogram` and `voronoi_cartogram`.
- New tests: the computer against `compute_velocity_anisotropic_rfft` (two thread settings, float32 and float64 input,
  even and odd grid sides), the former name, and the thread count with one processor.
- `mypy` and pre-commit.

Not covered: the full test suite, the performance notebook (its stored benchmark numbers were taken with pyFFTW), and
platforms other than Linux.
