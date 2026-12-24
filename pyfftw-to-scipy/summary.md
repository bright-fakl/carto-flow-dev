---
title: Replacing pyFFTW with scipy.fft
description: Whether carto-flow can drop pyfftw, with run times, accuracy, licenses and the size of the change.
kind: study
status: led-to
topic: flow, infra
project: carto-flow
date: 2026-12-24
inputs: carto-flow main after pull request 428; bundled US states, counties and world countries; a scratch patch, the library is unchanged
closed: 2026-12-24 09:33
---

## Short answer

carto-flow can drop `pyfftw` and use `scipy.fft`, which is already a dependency. Flow results are equal to rounding.
A first run in a new process is usually faster. Repeated large runs in one process with 1 thread, the default, are up
to about 15 % slower; with `parallel_fft=2` scipy is faster than pyFFTW. Decision D-50.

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

## Longer runs

Seconds. First: first run in a process, with planning. Warm: median of later runs in the same process (the case most
favorable to pyFFTW). Most warm medians rest on 2 runs.

| Case (grid) | pyFFTW 1t first / warm | scipy 1t first / warm | pyFFTW 2t warm | scipy 2t warm | FFT share, warm, pyFFTW / scipy 1t |
|---|---|---|---|---|---|
| counties 1024, 500 steps | 7.7 / 5.7 | 6.5 / 6.1 | 5.8 | 5.2 | 25 % / 28 % |
| counties 2048, 500 steps | 16.1 / 14.2 | 15.9 / 15.2 | 14.9 | 13.3 | 44 % / 50 % |
| world 1024, solve every step, 1000 steps (stress) | 26.8 / 25.1 | 27.6 / 29.0 | 25.4 | 23.2 | 61 % / 67 % |
| counties 512, solve every step, 1000 steps (stress) | 31.8 / 32.8 | 31.9 / 31.1 | - | 29.5 | 17 % / 16 % |
| states 512, solve every step, 248 steps | 3.7 / 3.2 | 3.1 / 2.9 | - | 2.8 | 44 % / 46 % |
| states 512, tight tolerance, 254 steps | 1.5 / 0.89 | 1.0 / 0.73 | - | 0.63 | 31 % / 32 % |
| counties ladder 256, 512, 1024 | 5.9 / 4.6 | 4.8 / 4.7 | - | 4.6 | 9 % / 8 % |
| states 256, 30 runs in one process | 0.62 / 0.24 | 0.32 / 0.24 | - | - | 7 % / 6 % |
| world 256, 30 runs in one process | 0.69 / 0.23 | 0.31 / 0.24 | - | - | 5 % / 9 % |

The 3 times slower single solve is on power-of-2 grids. Grids of real maps usually have a short side that is not a power
of 2, where the gap is small, and the FFT is only part of a run. pyFFTW plans for 0.2 to 2.8 s once per grid shape.

Peak memory is at most 0.89 GB (counties 2048), within 0.03 GB between the two libraries.

## Other users of the FFT

- Symbol flow layout (today 15 FFTW threads, with the patch 1): states 256: 0.54 against 0.54 s; states 1024: 10.4
  against 10.5 s; counties 256: 90 against 89 s. The FFT is under 15 % of the run.
- Voronoi raster field with elastic boundary: states, resolution 300: 2.4 against 2.5 s; resolution 1024: 7.9 against
  7.6 s.
- Long raster runs and the county symbol layout at 500 steps end visibly differently with the two libraries. The two
  agree to 1e-15 on every solve, and noise of 1e-15 added to pyFFTW's own input moves the raster result as much (at most
  16 % to 21 % of the map width at 200 steps). These runs are sensitive to rounding with either library.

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
