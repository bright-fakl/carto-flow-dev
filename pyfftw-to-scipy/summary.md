---
title: Replacing pyFFTW with scipy.fft
description: Whether carto-flow can drop pyfftw, with run times, accuracy, licenses and the size of the change.
kind: study
status: open
topic: flow, infra
project: carto-flow
date: 2026-12-24
inputs: carto-flow main after pull request 428; bundled US states, counties and world countries; a scratch patch, the library is unchanged
---

## Short answer

carto-flow can drop `pyfftw` and use `scipy.fft`, which is already a dependency. Results are equal to rounding, and a
whole flat-map run in a new process is faster in every measured case. Decision D-50.

## Whole run on a flat map

Seconds, median of 3 to 5 interleaved runs. Each run starts without stored FFTW plans, as in a new process. Grid is the
longer side. t = threads.

| Data, grid | pyFFTW 1t | scipy 1t | numpy 1t | pyFFTW 2t | scipy 2t | pyFFTW planning, 1t | FFT time, pyFFTW / scipy, 1t |
|---|---|---|---|---|---|---|---|
| states 128 | 0.32 | 0.20 | 0.20 | 0.33 | 0.21 | 0.12 | 0.002 / 0.003 |
| states 256 | 0.57 | 0.26 | 0.26 | 0.61 | 0.26 | 0.31 | 0.017 / 0.016 |
| states 512 | 1.01 | 0.54 | 0.50 | 1.08 | 0.49 | 0.47 | 0.14 / 0.14 |
| counties 256 | 2.38 | 2.11 | 2.32 | 2.48 | 2.03 | 0.31 | 0.04 / 0.04 |
| counties 512 | 4.92 | 4.07 | 4.12 | 4.94 | 4.26 | 0.47 | 0.41 / 0.38 |
| world 128 | 0.33 | 0.17 | 0.17 | 0.33 | 0.18 | 0.16 | 0.002 / 0.006 |
| world 256 | 0.55 | 0.26 | 0.29 | 0.66 | 0.31 | 0.30 | 0.014 / 0.023 |
| world 512 | 0.97 | 0.55 | 0.56 | 1.06 | 0.54 | 0.43 | 0.08 / 0.14 |

The sphere already uses `scipy.fft` and is not affected (world, 1t / 2t: grid 128 0.75 / 0.76, grid 256 0.96 / 0.94,
grid 512 1.20 / 1.18).

## One velocity solve

Milliseconds, 1 thread (2 threads in parentheses).

| Grid (rows x columns) | pyFFTW | scipy | numpy |
|---|---|---|---|
| 128 x 256 | 0.20 | 0.43 (0.70) | 0.45 |
| 256 x 256 | 0.49 | 0.80 (1.05) | 0.80 |
| 256 x 512 | 1.18 | 3.92 (3.47) | 3.91 |
| 331 x 512 | 6.0 | 8.1 (6.2) | 7.6 |
| 512 x 1024 | 8.8 | 15.5 (12.4) | 14.8 |
| 509 x 1021 | 43 | 45 (30) | 43 |

- A single solve with scipy is up to about 3 times slower on power-of-2 grids.
- In a process that repeats one grid shape, pyFFTW plans in 1 to 4 ms, and the difference is the FFT time column: at
  most 0.07 s per run here.
- Timing noise: most repeats within about 10 %, outliers up to about 55 % (world 512, scipy: 0.53 to 0.85 s).

## Accuracy

- Velocity fields: maximum relative difference 1.4e-15 (power-of-2, odd and prime grid shapes).
- Morphed geometries: same number of steps and status. Largest vertex difference 6e-15 of the map width, except
  counties at grid 512: 3e-10, where repeated pyFFTW runs differ by 1e-10.

## Licenses

- FFTW, shipped inside the pyFFTW package: GPL-2.0-or-later, or a paid license
  ([fftw.org](https://www.fftw.org/doc/License-and-Copyright.html)). pyFFTW's own code is BSD-3-Clause.
- scipy's FFT (pocketfft): BSD-3-Clause.
- No other strong GPL dependency without a runtime exception was found in the default install on Linux. Weaker copyleft
  remains: GEOS in shapely (LGPL-2.1), tqdm and certifi (MPL-2.0), libquadmath in numpy and scipy (LGPL-2.1+). The GDAL
  library of pyogrio and the optional extras were not checked.

## The change

About 11 lines added and 53 removed in `flow_cartogram/velocity.py` and `pyproject.toml`, plus the lock file, the
changelog and the pages and docstrings that name FFTW. With `pyfftw` import blocked, the flow, history, landmark,
symbol sphere, Voronoi and magnitude tests passed. The full test suite and pre-commit were not run on the patch.
The symbol flow layout, which passes no thread count, was not timed.
