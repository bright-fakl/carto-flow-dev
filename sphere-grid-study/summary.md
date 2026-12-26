---
title: A cubed-sphere or icosahedral grid for flow cartograms on the sphere (issue 418)
description: Profile of the current run time, a prototype solver and rasterizer for other grids, what an implementation takes, and a recommendation. The longitude-latitude grid is as accurate and faster to solve on; keep it.
kind: exploration
status: no-action
outcome: Keep the longitude-latitude grid; it is as accurate and faster to solve on.
issue: 418
topic: flow
project: carto-flow
date: 2026-12-23
inputs: bundled world data (176 countries, pop_est), synthetic caps and Legendre patterns
related: sphere-outline-representation
closed: 2026-12-26 18:20
---

## Result

- **Keep the longitude-latitude grid.** A cubed sphere or an icosahedral grid would not make a run faster or more accurate on the measured inputs.
- A cubed sphere with the same largest spacing has 25 % fewer cells (24,576 against 32,768; the current grid has 33 % more). Its solver is more than 5 times slower per solve, because the FFT in longitude is lost.
- The many small polar cells cost no accuracy and do not limit the time step. The current solver is about as accurate at a pole as elsewhere.
- Run time goes mostly into steps that do not depend on the grid: moving the vertices (default options) and the rotation fit of component scaling.
- The grid choice need not be coupled to the outline representation (issue 417).

Measured on main at `e3e7cad`, `projection="sphere"`, 2 numba threads, a shared machine (times vary by about 10 %). Scripts in `scripts/`, numbers in `results/`. The other grids are prototypes outside the library.

```python
options = MorphOptions(component_scaling="flow", show_progress=False)
morph = create_flow_cartogram(world, "pop_est", options=options, projection="sphere")
```

## Where run time goes now

![Stacked bars of run time by phase for four grid sizes, with and without component scaling](run_time.png)

Seconds, whole run. "Component scaling" is `component_scaling="flow"`.

| Run | total | vertex moving | rasterization | Poisson solve | rotation fit | coast distances | rest of component scaling | errors, setup, output |
|---|---|---|---|---|---|---|---|---|
| 128x64, default | 0.79 | 0.54 | 0.03 | 0.01 | | | | 0.21 |
| 256x128, default | 0.94 | 0.62 | 0.06 | 0.04 | | | | 0.22 |
| 512x256, default | 1.17 | 0.63 | 0.13 | 0.16 | | | | 0.26 |
| 1024x512, default | 2.16 | 0.67 | 0.39 | 0.71 | | | | 0.40 |
| 128x64, component scaling | 11.7 | 0.63 | 0.10 | 0.04 | 5.2 | 1.2 | 4.0 | 0.5 |
| 256x128, component scaling | 6.7 | 0.61 | 0.07 | 0.05 | 2.7 | 0.9 | 1.9 | 0.5 |
| 512x256, component scaling | 8.5 | 0.58 | 0.12 | 0.14 | 2.4 | 2.3 | 2.5 | 0.5 |
| 1024x512, component scaling | 20.9 | 0.69 | 0.38 | 0.70 | 2.5 | 9.5 | 6.2 | 0.9 |

- At the default grid, rasterization and solve are 11 % of a default run and 2 % of a run with component scaling.
- The velocity is recomputed about every 10 iterations (44 to 131 times per run here), so per-solve costs are paid about 50 times and vertex moving 500 times.
- The rotation fit does not depend on the grid except through the number of recomputations. The coast distances and the blend grow with the number of cells.
- The 1024x512 run with component scaling ended at a mean area error of 118 % after 500 iterations (other runs: about 1 %). One run; not investigated.

## Cells

Matched by the largest spacing between neighboring cells (1.406 degrees).

| Grid | cells | largest / smallest area | longest / shortest side, max | skew, max | finest spacing |
|---|---|---|---|---|---|
| longitude-latitude 256x128 (current) | 32,768 | 81 | 81 | 0 | 0.017° |
| cubed sphere, equiangular, N=64 | 24,576 | 1.40 | 1.70 | 29° | 1.01° |
| icosahedral hexagons, n=54 | 29,162 | 2.04 | 1.18 | 0 (orthogonal) | 0.96° |

33 % of the current cells are poleward of 60 degrees, which is 13 % of the earth.

## Solver accuracy and speed

Prototype for both other grids: the cotangent (linear finite element) Laplacian on the Delaunay triangulation of the cell centers, with exact cell areas, and a least-squares gradient. It is one solver for both grids, with no special case at face edges. Scripts: `grids.py`, `solver.py`, `speed.py`.

![Velocity error and time per solve against the number of cells](solver.png)

All three converge at second order. Velocity error for a Legendre pattern of degree 16 centered at a pole, and at 8 random points:

| Grid | cells | RMS, pole | RMS, elsewhere | max, pole | max, elsewhere |
|---|---|---|---|---|---|
| longitude-latitude 256x128 | 32,768 | 1.36 % | 1.01 % | 3.6 % | 5.0 % |
| cubed sphere N=64 | 24,576 | 1.41 % | 1.51 % | 6.0 % | 6.0 % |
| icosahedral n=54 | 29,162 | 1.22 % | 1.24 % | 5.5 % | 5.9 % |

Per cell, the three are within about 30 % of each other, and none is better everywhere.

Rasterization, solve and interpolation together: a dense circular region has an exact velocity; the table gives the mean error of the velocity at its 720 outline vertices (`caps.py`). The error is large for small circles on both grids, because the velocity has a kink at the outline.

| Circle radius, center | longitude-latitude 256x128 | cubed N=64 |
|---|---|---|
| 3°, 0.5° from a pole | 21 % | 26 % |
| 3°, 8 random places | 21 % | 23 % |
| 10°, 0.5° from a pole | 7.2 % | 7.9 % |
| 10°, 8 random places | 6.5 % | 7.2 % |
| 30°, 0.5° from a pole | 2.6 % | 2.5 % |
| 30°, 8 random places | 2.2 % | 2.5 % |

Time per velocity solve with gradient, in ms. Lon-lat grids have 4N x 2N cells, cubed grids 6 N x N.

| N | current (FFT + tridiagonal) | cubed: factored matrix (SciPy SuperLU) | factorization, factor size | cubed: multigrid + CG (PyAMG, tolerance 1e-4) | cubed: CG, diagonal preconditioner |
|---|---|---|---|---|---|
| 32 | 0.20 | 0.61 | 0.02 s, 5 MB | 6 | 13 |
| 64 | 0.59 | 3.3 | 0.1 s, 29 MB | 25 | 79 |
| 128 | 2.1 | 17 | 0.8 s, 152 MB | 127 | 679 |
| 256 | 12 | 93 | 13 s, 784 MB | 692 | |

The iterative times are without the gradient. A hand-written geometric multigrid for the cubed sphere was not tried. It would not reach the cost of an FFT and one tridiagonal sweep per wavenumber.

## Rasterization and vertex lookup

The prototype clips each ring to each face and reuses the library's coverage kernel in face angles (`rasterize.py`).

| World data | region area error, median / max (N=64) | cubed N=64 | current 256x128 |
|---|---|---|---|
| input outlines | 0.015 % / 0.30 % | 1.5 ms | 0.9 ms |
| outlines after the morph | 0.010 % / 0.31 % | 3.7 ms | 1.6 ms |

- Looking up the velocity of the 13,882 boundary vertices takes 0.38 ms on the cubed sphere (the row of ghost cells around each face costs another 0.09 ms per solve) against 0.57 ms now.
- **The prototype fails for regions larger than about a hemisphere**: circles of 110° and 150° radius have area errors of 10 % to 75 % (`large_caps.py`). Clipping does not know which way to close such a region. A rasterizer for the library needs a rule for which side is inside, the counterpart of today's pole closure and whole-sphere count. No country is affected.

## Estimated effect on a run at the default resolution

Estimate from the measured per-call times; no morph was run on another grid.

| | default run (0.94 s) | component scaling (6.7 s) |
|---|---|---|
| solve, 50 to 57 times | +0.13 s | +0.15 s |
| rasterization | +0.11 s | +0.12 s |
| vertex lookup, 500 times | -0.10 s | -0.10 s |
| coast distances and blend (25 % fewer cells) | | up to -0.4 s |
| total | about +0.15 s | between -0.3 and +0.2 s |

The prototype is not optimized. Even with a free solver and rasterizer a default run would gain at most about 0.2 s.

**Hypothesis "fewer small polar cells make it faster or more accurate": not supported.**
- Speed: the step length follows the equatorial spacing, not the smallest cell, and vertices move by interpolation, so small cells set no stability limit. They cost only their count.
- One cost is real: 30 % of the cells that the coast distance search visits are poleward of 60 degrees (13 % of the area), and 53 % are in windows that span all longitudes. This is bounded by the 0.9 s of that search.
- Accuracy: see the two tables above.

## Cheaper alternatives

Fewer latitude rows work with the current code (`grid=(256, 96)` has as many cells as the cubed sphere).

| Grid | default: time, mean error | component scaling: time, iterations, mean / max error |
|---|---|---|
| 256x128 | 0.93 s, 7.6 % | 6.4 s, 490 (stalled), 0.90 % / 300 % |
| 256x96 | 0.92 s, 7.9 % | 7.8 s, 393, 1.33 % / 9.7 % |
| 256x80 | 0.91 s, 8.0 % | 4.8 s, 380, 0.65 % / 9.8 % |
| 192x96 | 0.89 s, 8.9 % | 6.4 s, 484, 0.39 % / 9.9 % |

The differences in time with component scaling follow the iteration count, which changes with any grid change, and are not monotone in the number of cells. There is no case for a new default from these runs.

- **Equal-area latitude rows** (uniform in sin latitude) make all cells equal in area, but the row at a pole is then 10° tall at 256x128. Not recommended.
- **A reduced grid** (fewer columns near the poles) keeps latitude rows but complicates the solve across rows of different length. Not measured.
- **To speed up component scaling**, the rotation fit (2.4 to 5.2 s) and the coast distance search are the places to look, on the current grid.

## What an implementation takes

Line counts are estimates from the size of the prototype (`grids.py`, 350 lines for all grids) and of the current code.

| Part | Cubed sphere | Icosahedral |
|---|---|---|
| Cells, neighbors, areas | 6 arrays of N x N; neighbors across 12 edges and 8 corners; 100 to 150 | 10 n² + 2 cells, 12 with five neighbors; index table across 20 faces; 200 to 300 |
| Coverage fraction per cell | the scanline kernel per face, clipping, inside rule for large regions; 150 to 250 | hexagons are not a rectilinear raster: a new polygon-clipping kernel; 250 to 350 |
| Poisson solver | assembly, factorization, gradient; 100 to 150 | the same code |
| Discretization on non-orthogonal cells | skew up to 29°: a two-point flux does not converge; finite elements (prototype) or a 9-point stencil with cross terms | cells are orthogonal to their neighbor links: the standard two-point flux works |
| Velocity interpolation across face edges | ghost rows interpolated from the neighbor face; 100 to 150 | linear on triangles, shared nodes; 80 to 120 |
| Component scaling | distance search and window rewritten for faces (now sweeps longitude-latitude rows and columns); 150 to 250 | the same on a neighbor list; 150 to 250 |
| Saved fields and field animations | snapshots are 6 x N x N instead of 2-D arrays; resample to longitude-latitude for plots; 100 to 200 | a list of cells; resample for plots; 100 to 200 |
| Options, grid-size warnings, serialization | 50 to 100 | 50 to 100 |
| **Library total / tests** | **about 750 to 1,250 / 400 to 700** | **about 900 to 1,500 / 400 to 700** |

Removed if the longitude-latitude path of the flow cartogram goes away: `_sphere.py` (110 lines) and, per the issue 417 study, about 250 lines that close rings at the poles. The plane keeps its rectangular grid, so plotting and option code for 2-D fields stays.

Downsides:
- Own solver code, or a slower iterative one. A direct factorization uses only SciPy (already a dependency) and grows quickly in memory.
- Faces have seams: cell shape changes abruptly at the 12 edges, and the 8 corners are the most distorted places. The errors measured above showed no concentration there.
- Every flow result on the sphere changes.
- Anisotropy, `Dx`/`Dy` and density modulators assume a rectilinear array; on the sphere they are not supported today and would be harder to add.

Libraries (licenses read from their repositories): [PyAMG](https://github.com/pyamg/pyamg) is MIT and was only used for timing. [CHOLMOD](https://github.com/DrTimothyAldenDavis/SuiteSparse) is licensed by module; its supernodal module is GPL, and [scikit-sparse](https://github.com/scikit-sparse/scikit-sparse), which wraps it, is BSD-style itself. SciPy's [SuperLU](https://github.com/xiaoyeli/superlu) is BSD-style. No new dependency is needed for the factorized solver. [H3](https://github.com/uber/h3) (Apache 2.0) provides icosahedral hexagons but was not evaluated as a base for this.

## Interaction with the outline representation (issue 417)

That study proposes deciding unit vectors with great-circle edges together with this one.

- With the longitude-latitude grid kept, the two decisions separate. Unit vectors are then to be judged on defects alone (stage 4 of that study: convert if a defect needs it).
- A cubed sphere would not settle it either. Its rasterizer takes unit vectors and needs no continuous longitude or pole closure, but it still needs to know which side of a ring is inside.
- One qualification to that study's table: great circles are straight in the gnomonic plane of a face, but equiangular cells are not uniform there. The prototype rasterizes edges straight in face angles, as the current code does in longitude and latitude. Exact great-circle edges need subdivided edges or a kernel for non-uniform cells, on either grid.

## Recommendation

Close issue 418 without implementing either grid, and decide the representation of issue 417 independently. Reconsider a different grid if an accuracy defect near a pole is traced to the grid, or if the sphere solver must be a general sparse solve for another reason (for example anisotropic diffusion), which removes the speed advantage of the current grid.

## Not covered

- No morph was run on a cubed-sphere or icosahedral grid, so effects on convergence and result shape are unknown.
- No icosahedral rasterizer or interpolation was written; its numbers are cells and solver only.
- Equal-area cubed spheres, reduced grids and HEALPix were not measured.
- One dataset (world countries, population).
