---
title: A numba kernel for the area of a spherical cell clipped to the land
description: Where the sphere Voronoi exact solve spends its time, what a compiled Sutherland-Hodgman plus spherical-fan kernel replaces, measured accuracy and speed of a prototype, the end-to-end gain, and whether the kernel is useful elsewhere.
kind: exploration
topic: voronoi-sphere
project: carto-flow
branch: sphere-area-kernel-study (local only, prototype in the scratch directory, nothing pushed)
base: fix/voronoi-sphere-tiny-regions (PR 382, 306366a)
date: 2026-12-21
inputs: Natural Earth countries with a population (177), 12 most populous, Europe, Africa, continents; with and without premorph
---

Issue 385. Prototype and measurements; no PR.

## 1. Where the time goes (177 countries, premorph, PR 382 head)

`phases.py` wraps the functions with timers (the wrappers add a little overhead). Total 35.0 s:

| phase | time | calls |
|---|---|---|
| `_solve_exact` (two solves: sphere measure, then ellipsoid refinement) | 27.0 s | 2 |
| of which `_cells` (cell construction, clipping, boundary samples) | 24.1 s | 6347 (126 full, 6221 single-cell) |
| of which area of each cell (`_area` 1.5 s, `_ellipsoid_area` 1.3 s) | 2.7 s | 29 000 |
| relaxation on samples (`_owners`, numba, brute force over generators) | 5.0 s | 630 |
| premorph, inputs, final assembly | ~3 s | |

Every cell of every evaluation goes through the same shapely chain. Full evaluation of 177 cells at the start state, 187 ms (`cellphases.py`); a single-cell evaluation is 1.2 ms:

| step | full eval | single cell |
|---|---|---|
| `clip_cell` (numba, 8 triangles clipped by half spaces) | 1 % | 2 % |
| `ring` + `polygons` + `make_valid` (8 pieces) | 9 % | 9 % |
| `shared_edges` + `contains_xy(land, edge samples)` (Hessian) | 16 % | - |
| `union_all` of the 8 pieces | 14 % | 18 % |
| `STRtree` + `multipolygons` of the land parts | 5 % | 4 % |
| `get_parts(land)` + `STRtree(...)` rebuilt on every `_cells` call | 0 % | 14 % |
| `clip_by_rect` | 7 % | 5 % |
| `intersection` | 16 % | 17 % |
| `_polygons` (filter parts) | 11 % | 10 % |
| area, sphere measure (`segmentize` + `transform` + `area`) | 8 % | 8 % |
| area, ellipsoid measure | 13 % | 13 % |

Other inputs are not a problem: Europe (39 regions) is 3 s in total, the 12 most populous 2.5 s, Africa 3.6 s; the solve is below 0.7 s for each. The solve scales with the square of the number of regions (the single-cell fits use all other generators as half spaces), so only inputs of about 100 regions or more profit.

## 2. What the current code computes, and what a kernel replaces

- Cell: the cell of generator `i` is the intersection of the hemispheres `n_ij . x >= 0`, `n_ij = p_i - p_j`, `p = g exp(w)`. The numba `clip_cell` clips eight triangles of the sphere against them; `ring` turns each piece into a lon/lat polygon with great-circle edges densified at 0.5 degrees; shapely unions the 8 pieces.
- Land: shapely polygons in lon/lat; their edges are straight in lon/lat.
- Clipping: planar intersection of cell and land in lon/lat (land first clipped to the box of the cell).
- Area (the solve's measure): `segmentize(0.5 deg)`, map `(lon, lat) -> (lon, sin lat)` (sphere) or `(lon, sin(authalic lat))` (ellipsoid refinement), shoelace.
- Hessian: `shared_edges` samples the cell edges that lie on a neighbor's boundary; `contains_xy(land, samples)` flags the samples on the land; `add_boundaries` sums `length / |grad|`.

A kernel would replace everything from `ring` to the area. The cell polygons themselves are only needed at the end of each solve (output and the reported errors): 177 cells cost 0.3 s once.

Design options:

- (a) Sutherland-Hodgman on the sphere, then the area of the clipped loop as a fan of spherical triangles. Implemented. Details below.
- (b) Keep shapely for the clipping, speed only the area: the area is 8 % (sphere) and 13 % (ellipsoid) of an evaluation, so at most about 10 % of the solve, 3 s of 35 s. Not worth a kernel.
- (c) Cheap non-kernel steps in the current code: build `get_parts(land)` and the `STRtree` once per land, not per `_cells` call (14 % of a single-cell evaluation, about 1 s of 35 s); build the cell as one polygon instead of 8 pieces and a union. These are small and independent.

### The prototype (`kern.py`)

Land is flattened once: every polygon segmentized at 0.5 degrees in lon/lat, exterior counter-clockwise and holes clockwise, as unit vectors per ring, with a bounding cap per ring and chunks of 32 edges for the boundary scan. A cell is `normals (m, 3)` plus a point `ref` inside it (sum of the corners from `clip_cell`).

```python
@njit(cache=True)
def clipped_area(xyz, start, center, radius, whole, normals, ref, ellipsoid, step):
    total = 0.0
    for r in range(len(start) - 1):                 # every ring
        # cap test per half space: ring wholly outside -> skip, wholly inside all -> add precomputed area
        ...
        A[:n] = xyz[start[r]:start[r + 1]]
        for j in range(m):                          # Sutherland-Hodgman, concave subject, convex clip
            if not need[j]: continue
            side = A @ normals[j]
            if side.min() >= 0: continue
            for k in range(size):                   # keep inside vertices, add the chord crossing, normalize
                da, db = side[k], side[(k + 1) % size]
                if da >= 0: B[new] = A[k]; new += 1
                if (da >= 0) != (db >= 0):
                    f = da / (da - db)
                    x = A[k] + f * (A[(k + 1) % size] - A[k]); B[new] = x / norm(x); new += 1
            A, B, size = B, A, new
        total += fan(A[:size], ref)                 # sum of signed spherical triangles (ref, v_k, v_k+1)

@njit
def tri(r, a, b):                                   # Van Oosterom-Strackee
    return 2 * atan2(r . (a x b), 1 + r.a + a.b + b.r)
```

- Concave rings are fine: Sutherland-Hodgman against a convex region leaves connector edges along the clip circles that cancel in the signed area. Holes subtract by orientation. Multipolygons are rings that add. Rings through a pole (Antarctica) and rings at longitude 180 need no special case: all is in 3D, and the polar edge of the lon/lat ring collapses to one point. A signed area below zero by more than 1e-9 gets `4 pi` added (loops that go around a full circle of longitude).
- The ellipsoid measure maps every vertex to the authalic sphere (`sin beta = q(phi) / q(pi/2)`) and densifies edges longer than 0.55 degrees at 0.5 degrees first; the fan is then taken there. It agrees with `_ellipsoid_area` as the sphere version does with `_area` (same median and maximum errors).
- Boundary samples: for each cell edge on a neighbor's circle, the crossings of the land rings with that circle give the parity along the edge, the first sample is tested by point in polygon; only chunks of ring edges whose cap meets the circle are scanned (`edge_flags2`). This replaces `contains_xy` and does not change the sampling of `shared_edges`/`add_boundaries`.

## 3. Accuracy against the current code

Cells of the 177-country state (start of the exact solve, premorph), compared with the shapely areas (`t1.py`, `t2.py`, `t4.py`):

| check | result |
|---|---|
| total land, kernel vs shapely (sphere, ellipsoid) | 3.6305323 vs 3.6305318; 3.6292303 vs 3.6292298 (1.4e-7 relative) |
| per cell, relative error, 177 cells | median 1.5e-5, p95 5e-4, max 1.9e-2 (a cell of 1.6e-5 sr) |
| per cell, cells above 1e-3 sr | max 1.2e-3 (Mongolia), Norway 6.6e-4, Russia 2.4e-4 |
| same, against shapely at 0.05 degrees (the limit of both) | kernel median 1.5e-6, p95 3.7e-5; the shapely 0.5 degree measure itself is off 1.7e-5 median, 5e-4 p95, 2e-2 max |
| Hessian, entry by entry | diagonal differs by 0 (median), 2.4 % (p95), 7.5 % (max): edge samples near a coast flip |
| partition of unity: sum of cell areas against the land, random generator sets (12, 40, 120, poles included) | kernel 1e-15 (sphere), 1e-13 (ellipsoid); shapely 1e-9 |
| cell vs shapely, random sets, cells above 1e-3 sr | median 6e-6 to 1e-5, max 1.7e-4 |

So the kernel is more accurate than the measure it replaces: the differences come from the 0.5 degree chords of the shapely cells and the area of the land edges in lon/lat versus great arcs between vertices 0.5 degrees apart (about 1e-4 of a coastal cell). The target tolerance is `area_error_tol = 0.01`. The differences are far below it, but a cell of 1e-5 sr, where the shapely measure itself is 2 % off the limit, gets a visibly different area (see decisions).

## 4. Speed, per call and end to end

Best of 5, `t6.py` (a machine with a load average below 1):

| | current | kernel (Python driver) | kernel only (SH + fan) |
|---|---|---|---|
| full evaluation, area + Hessian | 121 ms (+9 ms area) | 40 ms | |
| full evaluation, area only | | 28 ms | 21 ms (118 us a cell) |
| ellipsoid measure, full | 134 ms | | 23 ms |
| single cell | 1.05 ms (+0.2 ms area) | 0.24 ms | |

The Python driver (neighbor lists, `clip_cell` call, ref, normals) is about 40 % of the kernel time; a loop written in numba would remove it.

End to end through the whole pipeline (monkeypatch `kpatch.py`: `evaluate` and the single-cell fits use the kernel, shapely builds the cells once at the end of each solve; the reported errors are still shapely's `_ellipsoid_area` of those cells):

| input | current | kernel | max / mean area error, current | same, kernel |
|---|---|---|---|---|
| 177, premorph: total | 35.6 s | 22-24 s | 0.205 / 0.0035 % | 0.246 / 0.0030 % |
| first solve (sphere measure) | 18.1 s (77 full, 5003 single) | 3.5 s (54, 4544) | | |
| second solve (ellipsoid) | 8.7 s (49, 1218) | 10.2-12.1 s (208, 1265) | | |
| 177, no premorph: total | 31.5 s | 13.0 s | 0.106 / 0.0010 % | 0.190 / 0.0053 % |
| first and second solve | 18.3 s, 6.6 s | 5.3 s, 1.2 s | | |
| Europe, 12 largest, Africa, continents | 2-4 s | the same (the solve is below 0.7 s) | 0.1-0.2 / 0.01-0.1 % | 0.15-0.2 / 0.01-0.1 % |

The second solve of the premorph case needs 208 full evaluations instead of 49: it starts from the end of the first solve, which differs from the shapely one at the 1e-4 level and ends elsewhere (the solver is path dependent; in the other cases the count is the same or lower). With the evaluation counts of the current run the kernel solve would take 126 x 40 ms + 6221 x 0.24 ms + the solver itself (about 2 s) = 8-9 s instead of 27 s, so the total would be about 18 s instead of 35 s.

Amdahl for 177 with premorph, the kernel with a Python driver: 35 s becomes about 18 s (2x); with all of it in numba (full evaluation about 15 ms, single cell below 0.1 ms) the solve is 3 s and the total about 12 s (3x), where `_owners` (5 s, brute force over samples times generators), the premorph and the Python of the solver (about 2 s) then dominate.

## 5. What the prototype does not handle

- A land that is the whole earth (`boundary="bbox"`): the lon/lat rectangle becomes a doubled meridian, whose fan area is 0 (4 pi expected). Needs the special case "area of the cell itself" (the cell alone, fan around its own reference).
- A land ring that wraps all longitudes without touching a pole (a user polygon such as a band `box(-180, -60, 180, 70)`): the whole-ring area is right (mod 4 pi), but clipping hits a chord between near-antipodal points (a division by zero in `normalize`). Needs edges split to below 90 degrees before clipping. Real land (a union of regions split at 180) does not have these.
- A region with weight 0 (no cell), a single region (no planes), ties in `ref` for degenerate cells (a zero sum of corners): the driver skips cells with fewer than 3 corners as the present code does; not tested otherwise.
- The land is fixed at 0.5 degree densification in lon/lat, like the area measure now. Cells outside the land's cap list are decided by caps of rings and chunks; tested on the 177 countries and random partitions only.
- The final shapely cells and the kernel areas are different measures (section 3): the reported error is shapely's, so a cell of 1e-5 sr can show more than the kernel's solve. Open decision.

## 6. Other places in carto-flow (profiled, `others.py`, 177 countries)

| place | time | where it goes | would the kernel help |
|---|---|---|---|
| flow cartogram on the sphere (`create_flow_cartogram(..., projection="sphere")`) | 2.1 s | 0.9 s in `sphere_rings` ring areas, already numba; areas are of rings in the equal-area plane, no clipping | no |
| `geodesic_area` (177 regions) | 0.06 s a call | pyproj `polygon_area_perimeter` | no |
| `symbol_cartogram` centroid and packing on the sphere | 9.7 s each | pyproj transformer 3.2 s (180 calls), numpy norms and reductions of the circle packing | no |
| tiles on the sphere | 6.6 s | pyproj transformer 2.8 s, rest in small pieces; the first run is numba compilation (27 s) | no |
| `compact_coverage(projection="sphere")` | 92 s | planar solver (`compaction/solver.py`, sparse LU, constraint loops) | no |
| `plot_globe` | 1.8 s | 1.2 s `shapely.intersection` of the outlines with the visible disk, in lon/lat | partly: it needs the clipped vertices back in lon/lat, not the area, so the loop would be reused but not the area function |
| `tiles/_sphere_grid.py` `_fan_areas`, `sphere_rings.unit_vectors` | negligible | numpy fans of spherical triangles | they are the same primitive (area of a loop of unit vectors), implemented again in numpy |

No other computation has a polygon area or clipping hot spot on the sphere, so there is no second user that justifies a shared utility today. The primitive (spherical fan area of unit-vector loops, hemisphere clipping) already exists three times.

## 7. Recommendation

Do it, with a modest scope: the gain is real only for large inputs (about 100 regions or more; the one that triggered it, 177 countries, goes from 35 s to about 18 s with the prototype's driver and about 12 s with a numba driver; with no premorph from 31.5 s to 13 s), and nothing changes below that. It is not a shared utility yet: keep it private in `voronoi_cartogram/_sphere_kernels.py` (prototype is about 300 lines of numba), and extract it to `geo_utils` when a second user appears.

PR split:

1. Small cleanups in `_cells`, no kernel: build `get_parts(land)` and the `STRtree` once, build the cell as one polygon where possible. About 1 s of 35 s, no change in results.
2. The kernel: `clip_area` (clipping plus spherical fan, sphere and authalic measure), the boundary flags, `_solve_exact` evaluating through it, shapely cells built once at the end of each solve. Tests: partition of unity on random generator sets with poles and longitude 180, agreement with shapely within 1e-3 on cells above 1e-3 sr, a land with holes and parts on both sides of longitude 180, the whole-earth land, edge splitting. Risk: path dependence of the solver (the second solve took 4x more evaluations in one case), and the measure decision below.
3. Optional: loop over cells in numba (single-cell fits below 0.1 ms) and the relaxation `_owners` (5 s: neighbor pruning or a kd-tree) once the kernel is in; after the kernel they are the next two largest items.

## Decisions for the user

1. Go ahead with PR 2 (kernel) and PR 1 (cleanups), or only PR 1? The gain is 2x for the 177-country input and nothing for small ones.
2. Which measure reports the area errors: shapely's `_ellipsoid_area` of the final cells (now; differs from the kernel by 1e-5 median, 1e-3 for small coastal cells, 2 % for cells of 1e-5 sr) or the kernel's (more accurate, also against the 0.05 degree limit, but a different number from the one a user gets by measuring the output polygons)? Alternative: keep a final polishing pass on the shapely measure (costs evaluations, takes back about a third of the gain).
3. Numba driver (all cells in one compiled call) in the same PR or a later one?
