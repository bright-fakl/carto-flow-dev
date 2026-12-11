---
title: "Cartograms on the sphere"
description: How each carto-flow cartogram can be produced for global data with spherical areas that match the targets, by an equal-area projection or by a native sphere algorithm; recommended route per cartogram, measured round-trip errors, and a first implementation plan.
kind: exploration
issue: 89
url: https://github.com/bright-fakl/carto-flow/issues/89
topic: flow, voronoi, symbol, proportional, noncontiguous
project: carto-flow
status: led-to
related: exploration-overview, sphere-3-0-decisions
date: 2026-12-09 15:00
before: main at 245a7b5, no sphere support (geographic input only triggers a warning)
after: scratch scripts only (data/); the library is unchanged
inputs: Natural Earth world countries (175 regions for the population variable, Antarctica dropped; 177 with the synthetic variable area x 2^U(-1,1)), spherical areas on the authalic sphere R = 6371007.181 m with pyproj Geod; synthetic spherical caps for the diffusion experiment.
closed: 2026-12-11 02:18
---

Investigation only: nothing under `src/` changed. Labels: **[measured]** by an experiment in `data/`, **[lit]** from the literature or documentation (source given), **[inference]** reasoning that was not tested.

## 1. Summary and recommendation

**Core fact [measured].** On an equal-area projection, a planar cartogram that stays inside the projection domain can be mapped back to the sphere with exact areas: densify the edges in the plane, then inverse-project. Round-trip error on the world map: mean 0.001 to 0.009 %, max 0.01 to 0.22 % (Lambert cylindrical, Mollweide and Eckert IV, 25 km densification). A projection that is not equal-area gives large errors: Robinson mean 16 %, max 63 %; longitude and latitude used as plane coordinates mean 38 %, max 215 %.

**Two failures of the plain planar route [measured].**

1. **Vertices leave the projection domain.** Such a point has no inverse, so the region cannot be put back on the sphere. With the population variable 2 to 8 regions are affected (China, Russia, Mongolia and Kazakhstan on Lambert cylindrical; Fiji, Russia, China and Japan on Mollweide). A mild synthetic variable still leaves 3 regions without an inverse on every equal-area projection.
2. **The antimeridian tears.** The points at longitude -180 and +180 are one point on the sphere, but they move independently in the plane. After inverse projection they are 85 to 740 km apart (median), up to 3100 km.

**Fix for both, cylindrical equal-area only [measured].** Use the Lambert cylindrical equal-area rectangle exactly, without margin: periodic FFT in longitude, reflecting (DCT, Neumann) boundary at the two pole lines, polygon copies shifted by plus and minus 2 pi R for rasterization, periodic interpolation of the velocity, and each ring unwrapped so that its edges take the short way in x. Result: 0 regions without inverse, 0 vertices beyond the pole lines, and a seam that is glued by construction.

**A native sphere solver at the price of the planar one [measured].** On the same grid (its cells are equal-area on the sphere) the planar Laplacian can be replaced by the Laplace-Beltrami operator: FFT in longitude plus one tridiagonal solve in latitude per wavenumber. It needs only numpy and scipy. It ran end to end on the world population data: 0 regions without inverse, round-trip error max 0.011 %, convergence like the planar solver.

**Recommendation, in order of value per effort**

1. **Sphere helpers (2 to 3 days).** Shared helpers: project to an equal-area CRS on the authalic sphere, inverse-project with densification and antimeridian handling, spherical area and a spherical area check.
2. **Per-region local Lambert azimuthal equal-area (LAEA) (1 to 2 days on top of 1).** For cartograms that act on each region alone: noncontiguous (Olson), proportional split and shrink, dot density. Areas are exact, there is no seam (also for multipart regions split at +-180), and shape distortion is low.
3. **Flow cartogram on the sphere (5 to 8 days).** Cylindrical equal-area coordinates with the Laplace-Beltrami solver, geographic input, lon/lat output, spherical error metrics. This answers issue 89 without a spherical-harmonics dependency.
4. **Voronoi on an equal-area projection (documentation only).** It works now when the boundary lies inside the domain; cells cannot cross the seam.
5. **Later, on demand:** native spherical power diagram (3 to 5 days without coastline clipping, +5 with); spherical circle packing for the symbol layouts (4 to 6 days); HEALPix or ISEA tile layout (5 to 10 days); compaction on the sphere (5 to 8 days).

**Not worth doing [inference]**

- **Multi-chart stitching** (cube faces, icosahedral faces, azimuthal per hemisphere): every chart border is a seam that needs the same velocity on both sides, which is a sphere solver in disguise with more code than the cylindrical equal-area plus Laplace-Beltrami solver.
- **Interrupted projections (Goode homolosine) for contiguous cartograms:** every interruption is a seam into which land flows.
- **Spherical harmonics (ducc0, healpy, pyshtools) for the flow solver:** the grids are not equal-area, so the exact rasterization of the library would need replacing. healpy and ducc0 are, to the agent's knowledge, GPL-2 (not checked); carto-flow is MIT.
- **Mesh or finite-element methods (Lyu, Lui and Choi 2024; Sargent 2024) as the main route:** heavy, and Sargent reports run times of hours.

## 2. Cartograms against routes

| Cartogram (module) | Planar equal-area projection | Per-region local LAEA | Cylindrical equal-area, periodic and reflecting | Native on the sphere | Recommended |
|---|---|---|---|---|---|
| Flow (`flow_cartogram`) | Exact if inside the domain; 2 to 8 regions leave it, seam tears 85 to 740 km | n/a (global) | Works [measured]; 4 to 6 days | Laplace-Beltrami on the cylindrical grid [measured], +2 to 3 days; full 3D advection for pole crossing: more | Cylindrical equal-area with Laplace-Beltrami |
| Noncontiguous / Olson (`noncontiguous_cartogram`) | Exact, but a multipart region split at +-180 is scaled about a centroid on the wrong side [inference] | Exact, no seam; 1 day | n/a | Scaling on the sphere has no unique definition; LAEA is the natural one | Local LAEA |
| Proportional split and shrink (`proportional_cartogram`) | Exact fractions | Exact; 1 day | n/a | No gain | Local LAEA |
| Dot density | Uniform on the sphere (equal-area) | Uniform | n/a | Trivial: sample uniform in sin(lat) and lon | Equal-area or LAEA |
| Voronoi, CVT, power (`voronoi_cartogram`) | Exact (cells clipped to a boundary inside the domain); the seam is a hard border; `ElasticBoundary` has the flow problems | Possible for a regional map | `ElasticBoundary` only | Spherical power diagram = 3D convex hull [lit]; 3 to 5 days, +5 with coastline clipping | Projection now, native later |
| Symbols: centroid, packing | Symbol areas exact in the plane; inverse images are not circles; no overlap test across the seam | n/a | Could wrap x in the overlap test | Caps with great-circle overlap test; 4 to 6 days | Projection for flat maps, native for globes |
| Symbols: flow layout | Same FFT solver, same seam and edge issues | n/a | As flow | Via the Laplace-Beltrami solver | Follows flow |
| Symbols: tiles (`layouts/tiles`, isotile) | Tiles have equal planar and spherical area; seam and outline cut the lattice | n/a | x-periodic lattice possible for squares | Equal-area global grid (HEALPix, ISEA3H/4T); 5 to 10 days | Projection now, HEALPix later |
| Compaction (`compaction`) | Areas exact; boundary length measured in the plane; seam edges would be moved [inference] | Per continent or region; 1 day | Pin seam vertices | Spherical areas and arc lengths in the mesh solver; 5 to 8 days | Local LAEA |

## 3. The projection route

### 3.1 What a planar cartogram on an equal-area projection guarantees

Let P map the sphere onto a domain D in the plane with Jacobian determinant 1, and let T be the planar cartogram map. The sphere-side result is the inverse of P applied to T applied to P.

**Guaranteed, if T(P(regions)) lies in D [measured]:**

- The spherical area of each output region equals its planar area. Round-trip error at most 0.22 % (max), 0.009 % (mean).
- Regions do not overlap on the sphere when they do not overlap in the plane, because P is a bijection on the interior of D [inference].
- The output can be reprojected to another equal-area projection without area change, if it is densified first [inference].

**Edges.** A straight edge in the plane is not a great-circle arc. On the world data (13,157 vertices, already dense), using vertices only with geodesic edges instead of densifying changed the mean error by at most 0.04 percentage points (Mollweide 3.32 % against 3.28 %). For sparse geometries (power-diagram cells, tiles, symbol polygons), densify in the plane before inverse projection; otherwise the edge error is first order [inference].

**Not guaranteed:**

- **Domain [measured].** The flow moves vertices beyond the outline (the pole lines of the cylindrical projection, the ellipse of Mollweide). Those points have no inverse. As a flat picture the result is still a valid equal-area cartogram, but it has no sphere-side meaning.
- **Seam [measured].** The planar algorithm sees the two copies of the antimeridian as unrelated map edges, so the map tears or overlaps along longitude +-180 when put back on the sphere. Regions on opposite map edges (Alaska and Chukotka, the two halves of Fiji) are neighbors on the sphere but not in the plane. The planar adjacency in `geo_utils.adjacency` misses them too [inference].
- **Poles.** The pole is a line in the cylindrical and Eckert IV projections and a point in Mollweide, Hammer and sinusoidal. A planar flow that moves the cylindrical pole line uncovers or overcovers the pole region; a reflecting boundary fixes it [measured]. On the cylindrical grid the rows are equally spaced in sin(lat), so at 512 x 162 cells the top row spans 81 to 90 degrees latitude; for high-latitude data an oblique or transverse cylindrical projection (`+proj=ob_tran`) would help [inference].
- **Isotropy.** The planar flow is isotropic in the plane, not on the sphere. Where the projection shears or stretches (high latitudes, edges of Mollweide), the deformation seen on the sphere is anisotropic. The Laplace-Beltrami solver on the same grid removes this [inference; shapes not measured].

### 3.2 Projections for cartograms

| Projection | Pros | Cons |
|---|---|---|
| Lambert cylindrical equal-area (and Behrmann, Gall-Peters, Smyth) | Rectangle; east-west exactly periodic, so FFT in x; pole lines allow a reflecting boundary; grid cells are equal-area on the sphere, so Laplace-Beltrami works on the same grid | Strong shape distortion at high latitude (display in another equal-area projection after the run); coarse latitude resolution near the poles |
| Mollweide, Hammer | Good world shapes; standard display | Curved outline: the seam pairs (x, y) with (-x, y) only on the outline, so no periodic FFT; most domain violations in the tests |
| Eckert IV, Equal Earth | Pole lines, good shapes | Curved sides: same seam problem as Mollweide |
| Sinusoidal | Simple formula | Strong shear at the edges; curved sides |
| Goode homolosine (interrupted) | Low distortion of continents | Every interruption is a seam; bad for contiguous cartograms; fine for per-region algorithms |
| LAEA per region | Exact areas, low distortion near the center; no seam for a region smaller than a hemisphere | Only for per-region algorithms or regional maps |
| Azimuthal per hemisphere, cube or icosahedral faces, HEALPix projection | Low distortion per chart | Chart borders are seams; stitching needs consistent velocities, which is a sphere solver [inference] |

### 3.3 Experiments

Data: Natural Earth world countries, longitude and latitude read on the authalic sphere. Planar runs use library defaults with `grid=512`.

**Experiment 1: round trip [measured]** (`data/exp1_projection_roundtrip.py`). Population variable, 175 regions:

| Projection | Library planar mean / max error | Round-trip mean / max | Sphere mean (densified / vertices only) | Vertices outside the domain | Regions without inverse |
|---|---|---|---|---|---|
| Lambert cylindrical | 2.25 / 1449 % | 0.001 / 0.011 % | 9.36 / 9.40 % | 722 | 8: Kazakhstan, Uzbekistan, Russia, Norway, Mongolia, Tajikistan, Kyrgyzstan, China |
| Mollweide | 1.36 / 505 % | 0.003 / 0.217 % | 3.28 / 3.32 % | 284 | 4: Fiji, Russia, China, Japan |
| Eckert IV | 2.17 / 627 % | 0.002 / 0.152 % | 4.67 / 4.67 % | 161 | 2: Fiji, Russia |
| Robinson (not equal-area) | 2.64 / 601 % | 16.0 / 63.3 % | 18.6 % | 113 | 2 |
| Lon/lat as plane | 3.75 / 1023 % | 37.9 / 214.7 % | 36.9 % | 15 | 0 |

The library maxima (Greenland, population 56 thousand) come from planar non-convergence, not from the projection. With the synthetic variable the equal-area round-trip max is at most 0.033 %; regions without inverse: cylindrical Russia, Greenland, Antarctica; Mollweide Fiji, USA, Russia; Eckert IV Fiji, Russia, Antarctica. Robinson gives a sphere mean of 19 %, lon/lat 54 %.

![Spherical error per region, five coordinate systems, population](exp1_roundtrip_pop_est.png)

![The same for the synthetic variable](exp1_roundtrip_synthetic.png)

**Experiment 1b: seam [measured]** (`data/exp1b_seam.py`). 81 probe pairs at longitude +-180, latitude -80 to 80, displaced through `displacement_coords`; gap is the great-circle distance between the two images:

| Data / projection | Median gap | Max gap | Probes without inverse |
|---|---|---|---|
| Population / cylindrical | 357 km | 586 km | 0 |
| Population / Mollweide | 739 km | 3103 km | 65 of 81 |
| Population / Eckert IV | 472 km | 608 km | 56 |
| Synthetic / cylindrical | 85 km | 185 km | 0 |
| Synthetic / Mollweide | 749 km | 849 km | 76 |
| Synthetic / Eckert IV | n/a | n/a | 81 |

**Experiment 2: cylindrical with periodic or sphere boundary [measured]** (`data/exp2_cea_periodic.py`). Re-implements the flow step of the library (exact rasterization, Poisson potential, normalized velocity, explicit Euler, 800 steps of at most half a cell, about 0.39 degree cells). Modes: *padded* (fully periodic FFT with 50 % margin, as in the library), *periodic* (the rectangle exactly; FFT in x, DCT-II in y; polygon copies at +-2 pi R; periodic bilinear interpolation; per-ring unwrapping), *sphere* (same grid with the Laplace-Beltrami operator: finite volumes in (lon, sin lat), FFT in longitude, tridiagonal solve per wavenumber).

| Mode | Planar mean error after 800 steps | Sphere median | Round-trip max | Vertices beyond pole lines | Regions without inverse | Seam |
|---|---|---|---|---|---|---|
| padded | 6.6 % | 0.16 % | 0.048 % | 838 | 7 | discontinuous: v_x differs by about 0.35 of max between the two sides |
| periodic | 8.0 % | 0.35 % | 0.087 % | 0 | 0 | continuous |
| sphere (Laplace-Beltrami) | 6.2 % | 0.25 % | 0.011 % | 0 | 0 | continuous |

The integrator is crude, so no mode is fully converged after 800 steps; the comparison between modes is what counts. Run time is 25 to 37 s per mode in unoptimized Python.

![Padded, periodic and Laplace-Beltrami modes: result, convergence, east-west velocity across the antimeridian](exp2_cea_periodic.png)

![Input against the Laplace-Beltrami population cartogram in orthographic views](exp2b_globe_views.png)

Lessons: consecutive ring vertices more than half a turn apart in x must be shifted by multiples of 2 pi R, and the ring must be closed exactly again afterwards (the cumulative sum rounds). Densify in the plane, never in lon/lat: densifying in lon/lat makes an edge across +-180 follow a parallel around the globe (an early figure showed false circles around the pole).

## 4. The native 3D route

### 4.1 Literature

- **[lit] Gastner, Seguy, More (2018).** Fast flow-based algorithm for density-equalizing map projections, PNAS 115(10):E2156 to E2164, arXiv:1802.07625. Planar. Whether it treats the sphere was not checked.
- **[lit] Gastner and Newman (2004).** Diffusion cartograms, PNAS, arXiv:physics/0401102. Planar.
- **[lit] Li and Aryana (2018).** Diffusion-based cartogram on spheres, Cartography and Geographic Information Science 45(5):464 to 475. Extends diffusion to the sphere; a search abstract says the spherical formulation needs no boundary conditions and is invariant to rotation. The full text could not be read (403), so the grid and solver are not verified.
- **[lit] Lyu, Lui, Choi (2024).** Spherical density-equalizing map for genus-0 closed surfaces, SIAM J. Imaging Sciences 17(4):2110 to 2141, arXiv:2401.11795. Conformal map to the sphere, then density equalization; triangle mesh, lumped Laplace-Beltrami (from the search summary, not read in full). No code link found.
- **[lit] Choi and Rycroft.** Density-equalizing maps for simply connected open surfaces, arXiv:1704.02525. Title only.
- **[lit] Sargent (2024).** Minimum-distortion continuous cartograms by numerically optimized meshes, arXiv:2411.17129. Verified from the HTML version: sphere variant on a subdivided octahedron (15,396 triangles), area error below 0.003 in most cases, run time 1 h 37 min (sphere) to 4 h 13 min (hybrid), final display on Equal Earth; code at github.com/rsargentmath/cartogram-gradient-descent. Sargent cites Li and Aryana as the only earlier sphere method and notes that a final projection step is still needed.
- **[lit] Hennig (PhD thesis, Sheffield 2011) and Worldmapper.** Gastner-Newman on a global equal-size grid based on cylindrical equal-area. From search summaries only.
- **[lit] Sugihara (2002).** Laguerre Voronoi diagram on the sphere, J. Geometry and Graphics 6(1). The spherical power diagram is built from a 3D convex hull in O(n log n); the bisectors are great circles (abstract verified).
- **[lit] Spherical CVT.** Du, Gunzburger and Ju (2003), from memory, not checked.
- **[lit] Tooling.** `scipy.spatial.SphericalVoronoi` has `calculate_areas` but no weights (documentation verified). spherely (shapely-like API on S2) is described as early stage. pyproj Geod gives spherical or ellipsoidal polygon areas.
- **Not found:** HEALPix-based cartograms, Dorling cartograms on the globe, or tile cartograms on a sphere tiling. A deeper search might find them.

### 4.2 Experiment 3: diffusion cartogram on the sphere [measured]

`data/exp3_sphere_diffusion.py`. Gastner-Newman diffusion on a lat-lon grid: finite volumes with exact cell areas, implicit Euler with FFT in longitude and a tridiagonal solve in latitude, no pole boundary condition (face length cos(lat) is 0), velocity as a 3D tangent vector, Heun steps in 3D, renormalized to the sphere. Six spherical caps (one crosses the antimeridian, one contains the North Pole), target density 0.4 to 6; check: solid angle of the output polygons with great-circle edges.

| Cells | Steps | Time | A (antimeridian, 4) | B (pole, 2.5) | C (0.4) | D (3) | E (6) | F (0.5) | Land total |
|---|---|---|---|---|---|---|---|---|---|
| 90 x 180 | 141 | 1.1 s | +2.62 % | -0.28 % | -2.42 % | +0.90 % | +2.70 % | +4.32 % | +1.58 % |
| 180 x 360 | 163 | 2.5 s | +1.88 % | -0.26 % | -3.45 % | +0.69 % | +2.23 % | -1.07 % | +1.04 % |
| 360 x 720 | 208 | 15.6 s | +1.18 % | -0.20 % | -2.42 % | +0.42 % | +1.57 % | -1.10 % | +0.64 % |

Mass is conserved to 3e-13. At 180 x 360 the errors depend on the step size (a limit of 0.1 cell instead of 0.3 gives C +6.0 % and F +8.2 %), so they come from the singular velocity -grad(rho)/rho at density jumps in pure diffusion, not from the poles or the antimeridian. The antimeridian and pole caps have errors no larger than the others. The library's approach (rasterize again at every step, Poisson potential) avoids that error; experiment 2 uses it with the Laplace-Beltrami operator.

![Diffusion cartogram on the sphere, 180 x 360 cells](exp3_sphere_diffusion_180.png)

### 4.3 Options for a sphere solver

| Option | Grid and rasterization | Solver | Pole crossing | Dependencies | Verdict |
|---|---|---|---|---|---|
| Cylindrical grid + Laplace-Beltrami | equal-area cells; existing exact shapely rasterization in cylindrical coordinates (with +-2 pi R copies) | FFT + tridiagonal per wavenumber | Vertices cannot cross a pole; pole lines stay fixed, so Antarctica stays at the pole | numpy, scipy, shapely | Recommended [measured] |
| Lat-lon grid + 3D advection (experiment 3) | needs spherical rasterization of polygons | same | Yes | spherical polygon clipping (own code or spherely) | Second step, if pole crossing matters |
| Spherical harmonics (pyshtools, ducc0, healpy) | Gauss-Legendre or Driscoll-Healy grid, not equal-area | diagonal, -l(l+1) | Yes | heavier, licenses | Not worth it |
| HEALPix or icosahedral mesh + finite elements | equal-area pixels, mesh rasterization | sparse Laplacian | Yes | healpy (GPL) or own mesh | High effort |

## 5. Findings per cartogram

### Flow (`flow_cartogram`)

1. **Planar assumptions** (`velocity.py`, `algorithm.py`, `grid.py`, `density.py`): regular cell-centered Cartesian grid with a default margin of 0.5; exact rasterization of shapely polygons, outside filled with the mean density; Poisson solve by a fully periodic 2D FFT (pyfftw), normalized gradient; bilinear interpolation in `displace_coords_numba`; planar areas for the errors; Euclidean step sizes. The CRS only scales units; geographic input only triggers a warning.
2. **Cheapest correct route:** cylindrical equal-area on the authalic sphere with periodic x and reflecting y [measured], then the Laplace-Beltrami velocity on the same grid [measured]. Steps: (a) geographic input to cylindrical equal-area; (b) grid = the rectangle exactly; (c) rasterize with +-2 pi R copies; (d) new velocity computer; (e) periodic x in the displacement kernel and clamping at the pole lines; (f) per-ring x unwrapping after each step; (g) output inverse-projected after densification as lon/lat with antimeridian handling; (h) errors on spherical areas. Features to review or disable: density and velocity modulators (border extension, boundary decay), anisotropy, quadtree windows, prescale, landmarks and divergence. Size: 4 to 6 days for the periodic mode, +2 to 3 for Laplace-Beltrami. Pole crossing in 3D is out of scope for a first version.
3. **"Without changing the areas":** the spherical area of each output region (edges as images of densified straight segments) equals value share times total area. Checks: Geod area against target; round-trip error below 0.1 %; the two images of each +-180 pair coincide; no vertex beyond the pole lines; total area conserved; invariance under a rotation in longitude (exact) and, for Laplace-Beltrami, approximate invariance when the pole is moved (oblique projection).

### Noncontiguous / Olson (`noncontiguous_cartogram`)

1. Planar areas, `shapely.affinity.scale` about the planar centroid by sqrt(density ratio); warns for geographic input.
2. Per region: project to a LAEA centered on the region's spherical centroid, scale there, inverse-project after densification. Areas are exact and there is no seam. On a global projection with `multipart="group"`, Russia's piece west of -180 would be scaled toward a centroid on the other side of the map [inference]. Scaling on the sphere has no unique definition; scaling in a centered LAEA is the natural one. Size: 1 day on top of the shared helpers.
3. Check: Geod area of every output equals value over reference density, with the reference density computed from spherical areas.

### Proportional split, shrink, partition and dot density (`proportional_cartogram`)

1. Shrinking by buffers and root finding on planar area; splitting by lines with area fractions; dot density by rejection sampling uniform in the planar bounding box.
2. Per-region LAEA gives exact area fractions. In `shell` thickness mode the distance is measured in the LAEA metric, close to geodesic near the center [inference]. Dot density is already correct on any equal-area projection; on lon/lat input dots over-sample high latitudes (the counts are correct, the placement is not) [inference]. Native alternative: sample uniform in sin(lat) and lon. Size: 1 day.
3. Check: Geod area of each part over Geod area of the region equals the fraction; for dots, a chi-square test of counts per equal-area sub-cell.

### Voronoi, CVT, power (`voronoi_cartogram`)

1. Euclidean nearest-neighbor raster labeling; exact scipy Voronoi with shapely clipping to the union boundary; power diagram with half-planes and a Newton solve on planar clipped areas; geodesic breadth-first labeling on raster pixels; `ElasticBoundary` with an FFT flow.
2. Projection now: with a fixed boundary inside the domain the cells stay inside, so areas are exact [inference from the round trip]. The seam is a hard border, distances are Euclidean in the projection, and `ElasticBoundary` has the flow problems. Native: the spherical power diagram is the central projection of a 3D polytope [lit, Sugihara 2002], built with `scipy.spatial.ConvexHull` on the dual points, with great-circle edges. The Newton solve carries over with shared arc length and angular distance [inference]. A whole-sphere partition is 3 to 5 days; clipping cells to coastlines needs spherical polygon intersection, +5 days.
3. Check: Geod or solid-angle areas of the cells (great-circle edges for native cells, densified edges for projected ones); the cells tile the boundary without overlap.

### Symbol cartograms (`symbol_cartogram`)

1. Centroid and packing: Euclidean overlap tests and forces on circles and axis-aligned squares. Flow layout: `VelocityComputerFFTW` on a planar grid. Tiles: planar isotile lattice in a window around the map, assignment and annealing with planar distances, adjacency from a planar neighbor test.
2. Projection: a symbol of planar area A has spherical area A; the inverse image is not a cap away from the projection center, and the overlap test ignores the seam. Good for flat maps. Native packing: a cap of area A has angular radius arccos(1 - A / (2 pi R squared)); caps overlap when the great-circle distance is below the sum of radii; forces act in the tangent plane; 4 to 6 days. Native flow layout follows the flow Laplace-Beltrami solver. Native tiles need an exactly equal-area global grid: HEALPix (12 N squared cells, curved quadrilaterals) or ISEA aperture-3 or -4 grids (tools: DGGRID, dggal), from general knowledge, not verified. H3 is not equal-area [from memory], so it does not give equal tile area. The tile pipeline would need a `SphericalTiling` providing cell polygons in lon/lat, unit-vector centers and adjacency; 5 to 10 days.
3. Check: symbols: cap areas or Geod areas of the densified inverse images equal the targets, pairwise great-circle distance at least r_i + r_j. Tiles: equal Geod areas of all cells (HEALPix: exact), tile count proportional to value, adjacency across the antimeridian present.

### Compaction (`compaction`)

1. Shared-vertex mesh; planar shoelace areas held, planar boundary length minimized, pulls toward original positions; snapping and junction detection with planar tolerances.
2. Projection: run on a local LAEA of the coverage (continent or country); area constraints are then exact on the sphere and length is judged in the LAEA metric. On a global equal-area projection the +-180 edge and the projection outline would appear as coast and be moved; those vertices would need pinning [inference]. Native: vertices on the unit sphere, area as the sum of signed triangle solid angles with an analytic gradient, arc lengths on the sphere; 5 to 8 days.
3. Check: Geod areas of the output equal the input or target areas to the solver tolerance; neighbors still share vertices.

### Shared: adjacency (`geo_utils/adjacency.py`)

Planar tolerances, so regions that touch across +-180 are not found [inference]. A sphere variant can test against copies shifted by +-360 degrees. Under a day, and useful for tiles, groups and prescale.

## 6. First implementation and open questions

**Step 1: `carto_flow.geo_utils.sphere` (2 to 3 days).** `equal_area_crs(kind=..., lon_0=..., lat_0=...)` on the authalic sphere (or on WGS84 through the authalic latitude); `to_sphere(gdf, densify=25_000)` (densify in the plane, inverse-project, wrap longitudes, optionally split at +-180 for display); `spherical_area(geoms)`; `check_spherical_areas(result, targets)` returning per-region log2 errors. Docs: run on an equal-area projection, put back on the sphere, check, with the domain and seam caveats.

**Step 2: per-region LAEA (1 to 2 days).** An option or wrapper for the noncontiguous, partition and dot-density functions that accepts geographic input.

**Step 3: flow on the sphere (5 to 8 days).** API such as `MorphOptions(domain="sphere")` or `create_flow_cartogram(..., sphere=True)` accepting geographic input. Internals: cylindrical equal-area without margin in x, +-2 pi R copies, a `SphereVelocityComputer` (FFT plus tridiagonal, numpy and scipy only), periodic displacement, pole clamping, ring unwrapping. Output: lon/lat; spherical errors. Unsupported options raise an error at first.

**Checks that prove the areas are right:**

1. Geod area against target per region, same tolerances as the planar run.
2. Round-trip error (spherical against planar) below 0.1 %.
3. Seam probes at +-180: identical images.
4. No vertex beyond the pole lines; regions that touch a pole line keep touching it.
5. Total area conserved.
6. Rotation tests: a shift in longitude gives an identical result; a 90 degree pole rotation through an oblique projection gives the same areas within the discretization error (Laplace-Beltrami mode only).
7. Visual before and after on a globe (orthographic views) and on Equal Earth.

**Open questions**

- **Pole crossing.** A vertex cannot cross a pole in cylindrical coordinates. Is that acceptable (the poles are ocean or Antarctica in practice), or is 3D advection with spherical rasterization needed? Experiment 3 shows the advection; spherical rasterization of polygons is the missing piece.
- **Regions that contain a pole.** Antarctica works because its southern edge lies on the fixed pole line. Arbitrary pole-containing polygons from other sources need normalization on input.
- **Resolution near the poles.** The top row spans 81 to 90 degrees at 162 rows. Offer an oblique projection centered on the data automatically?
- **Ellipsoid.** Map WGS84 to the authalic sphere (exact areas, sphere dynamics) or use an ellipsoidal cylindrical equal-area (exact areas, slightly non-spherical dynamics)? The study used a sphere throughout.
- **Output format.** Lon/lat polygons that cross +-180 do not plot correctly in geopandas without splitting. Keep them unwrapped, split them, or return a projected GeoDataFrame plus a converter?
- **Library features** (quadtree windows, adaptive step, landmarks with uniform correction, anisotropy): which carry over in version 1?
- **Literature to read in full before citing:** Li and Aryana (2018), Lyu, Lui and Choi (2024), and whether any HEALPix-based or globe Dorling cartogram exists.
- **Seen in passing, not sphere issues:** Greenland's population cartogram error stays at 500 to 1450 % on all projections (planar convergence for a large region with a tiny value); the Falkland Islands are under the error floor (reported as 0 % with an area about 8 times the target).

## Files

Scripts in `data/` (run from a worktree root with `PYTHONPATH=src NUMBA_NUM_THREADS=2`): `common.py`, `exp1_projection_roundtrip.py` (argument `pop_est` or `synthetic`), `exp1b_seam.py`, `exp2_cea_periodic.py` (argument: steps), `exp2b_globe_views.py`, `exp3_sphere_diffusion.py` (arguments: n_lat, step limit in cells, tau_max). Results: `exp1_results_*.json`, `exp1b_results.json`, `exp2_results.json`, `exp2_log.txt`, `exp3_results_*.json`. The two parquet outputs of experiment 2 are not kept.

## Sources

- Gastner, Seguy, More 2018: arxiv.org/abs/1802.07625
- Gastner and Newman 2004: arxiv.org/abs/physics/0401102
- Li and Aryana 2018, doi:10.1080/15230406.2017.1408033
- Lyu, Lui, Choi 2024: arxiv.org/abs/2401.11795
- Choi and Rycroft: arxiv.org/abs/1704.02525
- Sargent 2024: arxiv.org/abs/2411.17129
- Sugihara 2002: geodesic.mathdoc.fr/item/JGG_2002_6_1_a5
- scipy SphericalVoronoi: docs.scipy.org/doc/scipy/reference/generated/scipy.spatial.SphericalVoronoi.html
- spherely: spherely.readthedocs.io
- Hennig thesis: etheses.whiterose.ac.uk/1671
