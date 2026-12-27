---
title: A numba kernel for the area of a spherical cell clipped to the land
description: Where the sphere Voronoi exact solve spends its time, what a compiled Sutherland-Hodgman plus spherical-fan kernel replaces, measured accuracy and speed of a prototype, the end-to-end gain, and whether the kernel is useful elsewhere.
kind: exploration
topic: voronoi-sphere
project: carto-flow
branch: sphere-area-kernel-study (local only, prototype in the scratch directory, nothing pushed)
base: fix/voronoi-sphere-tiny-regions (PR 382, 306366a)
date: 2026-12-21
related: voronoi-sphere-kernel
inputs: Natural Earth countries with a population (177), 12 most populous, Europe, Africa, continents; with and without premorph
status: led-to
closed: 2026-12-26 23:28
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

---

# Follow-up (supersedes sections 4, 5 and 7 where they differ)

Files: `kbd.py` (the kernel as now designed), `kdrv.py` (numba driver), `kern.py` (land preparation, fan helpers; its Sutherland-Hodgman part is superseded), `kpatch.py` (pipeline patch), `ladder.py`, `plot.py`, `speedup.png`, tests `t8.py`-`t15.py`.

## A. The clipping design changed: boundary decomposition instead of Sutherland-Hodgman

The Sutherland-Hodgman prototype closes the clipped loop with a chord between the point where a ring leaves a half space and the next point where it enters. On a sphere that chord is ambiguous when the two points are far apart (a ring wider than the cell, such as a band around the earth): near-antipodal chords divide by zero, and choosing the arc of the circle instead (counterclockwise around the normal) is wrong for concave rings, whose connectors overlap and cancel only as short chords. The prototype of section 2 therefore cannot be made correct by a local fix.

The kernel now uses the exact decomposition of the boundary of an intersection, `boundary(A ∩ B) = (boundary(A) inside B) + (boundary(B) inside A)`:

1. each land edge, clipped to the cell by parameter interval (`t0, t1` over the half spaces): an arc piece, with the orientation of its ring;
2. each cell edge (an arc of a bounding great circle, counterclockwise around its normal), cut at the crossings with the land rings and kept where the land is: parity from the crossings, and the parity of the middle of the piece from a point-in-polygon test.

Each piece is a spherical triangle from a point inside the cell (fan area; for the ellipsoid, vertices on the authalic sphere and edges longer than 0.55 degrees densified at 0.5 degrees). No chord exists, so nothing depends on the distance between points. The crossings of step 2 are also the boundary flags of the Hessian samples, so `edge_flags` can share the scan (about 80 lines saved against the prototype, where they are separate). Holes and multipolygons are rings with their orientation; rings through a pole and at longitude 180 need no case.

Accuracy is that of section 3 (median 1.5e-5, cells above 1e-3 sr: max 1.2e-3 against the 0.5-degree shapely measure; partition of the land by random cell sets 1e-6 to 1e-7 against the planar land area). Per call: 17.5 ms for 177 cells (sphere), 20 ms (ellipsoid), against 21 and 23 ms of the Sutherland-Hodgman version.

A bug found on the way, in my first ladder run: wrapping loop areas modulo 4 pi must treat holes (negative) apart from exteriors; the first kernel ladder ran with that error and its numbers (errors up to 1e5 %) were discarded. The numbers below are from the corrected code.

## B. The three unhandled items (item 2 of the follow-up)

| item | principled handling | status in the prototype | lines | blocker? |
|---|---|---|---|---|
| `boundary="bbox"`, whole-earth land | the land covers the sphere, so the area of a cell is the area of the cell: fan of the pieces of `clip_cell` (their orientation differs per octant, so absolute values). Detected by a property of the land, its area in (lon, sin lat) equal to 4 pi, not by the option name | partition of the sphere 0 (sphere) and 2e-16 (ellipsoid) over 90 random cells; per cell within 5e-5 of the shapely 0.5-degree area | 10 | no |
| user polygon wrapping all longitudes without a pole (band) | falls out of the boundary decomposition: no chords. Whole-ring area from the fan is known modulo 4 pi, resolved by orientation (exterior positive, hole negative) | `box(-180,-60,180,70)`, `box(-180,10,180,40)`, ellipsoid too: partition error 1e-6 to 3e-6, max abs difference to shapely per cell 4e-6 to 3e-5, cells crossing longitude 180 included (30-cell random sets, three seeds) | 0 extra (the design) + 8 for the modulo | no |
| zero-weight region, single region, degenerate cell | zero weight: the driver evaluates `present` regions only (as the code does now), no cell. Single region: no half space, every ring is wholly inside, the area is the sum of the ring areas (falls out). Degenerate cell (fewer than 3 corners after `clip_cell`): area 0, like the current `_polygons` | single region 0.565441 vs land 0.565445; cells emptied by large offsets (23 of 25) equal in number to shapely, difference 4.5e-6; Europe with two weights 0 through the whole pipeline: converges, max 0.030 % (current code 0.246 %), no empty-cell error | 6 | no |

None is a blocker; none needs a special case that hides a defect. What stays open is not in these three: cells of very different scale in one solve (a cell of 1e-7 sr next to land edges at 0.5 degrees), where the area function is smooth (checked for the Falkland cell, kernel and shapely curves agree to 1e-2 relative at 4e-7 sr), but the solver fit tolerance is the limit (see E).

## C. Speed-up ladder (item 1)

Run on the corrected kernel with the numba driver (`kdrv.py`); current code = PR 382 head. Best of 3 (best of 1 for 177 countries), one process each side by side, 2 threads each; load average below 1 when started. The current code ran 30-40 s on world inputs that took 35-46 s in the earlier session of this study, so absolute times move by about 20 % with load; ratios are within runs of the same session. Plot: `speedup.png` (time current vs kernel with y = x, 3x and 10x lines; speed-up against current time; hollow markers = kernel time for the number of evaluations that the current run needed).

| input | n | current | kernel | speed-up | at equal work | max / mean error, current | same, kernel |
|---|---|---|---|---|---|---|---|
| 12 most populous, premorph | 12 | 1.5 s | 0.9 s | 1.6x | 1.6x | 0.14 / 0.066 % | 0.19 / 0.103 % |
| continents, premorph | 6 | 1.9 s | 1.6 s | 1.2x | 1.2x | 0.11 / 0.032 | 0.21 / 0.049 |
| Europe, premorph | 39 | 1.8 s | 1.2 s | 1.5x | 1.5x | 0.08 / 0.003 | 0.09 / 0.004 |
| Africa, premorph | 51 | 2.8 s | 2.8 s | 1.0x | 1.0x | 0.18 / 0.017 | 0.15 / 0.014 |
| 50 random countries, no premorph | 50 | 14.9 s | 1.9 s | 7.8x | 8.9x | 0.24 / 0.010 | 0.21 / 0.014 |
| 100 random countries, no premorph | 100 | 40.2 s | 5.7 s | 7.1x | 8.4x | 0.08 / 0.004 | 1.41 / 0.019 |
| 100 random countries, premorph | 100 | 30.5 s | 4.0 s | 7.6x | 7.6x | 50.8 / 1.70 (a cell the solve cannot reach) | 50.9 / 1.87 |
| 177 countries, no premorph | 177 | 30.1 s | 9.6 s | 3.1x | 3.1x | 0.11 / 0.001 | 0.15 / 0.005 |
| 177 countries, premorph | 177 | 30.6 s | 16.3 s | 1.9x | 2.5x | 0.21 / 0.0035 | 0.25 / 0.0030 |

Correction to section 1: the solve is not a problem only for inputs of 100 regions or more by count; it depends on how many single-cell fits are needed. The 50 and 100 country subsets without the flow morph take 15 and 40 s, longer than the 177 with premorph, because the tiny regions (islands) need 15 000 to 45 000 single-cell fits. The kernel helps these most (7 to 8x). Inputs that are already 1.5 to 3 s (continents, Europe, Africa, 12 largest; the time is the flow premorph and imports) gain 1 to 1.6x: nothing to win, nothing lost.

Per-cell cost of the solve (solve time / cells evaluated): current 0.67 to 0.86 ms per cell; kernel 0.05 to 0.06 ms per cell on the 50 and 100 subsets, 0.11 to 0.18 on the 177 (there the solve contains the `_owners`-free part only; the rest is solver Python). That is 12 to 15x per evaluated cell, 4.5x on the 177 premorph.

Path dependence: in the 177 premorph run the kernel needs 262 full evaluations instead of 126 (the second solve starts from a different end of the first); per-evaluation costs are therefore reported, and the hollow markers give the kernel time at the current run's evaluation count (12.1 s instead of 16.3 s). The other inputs have the same evaluation counts within 20 %.

Where the rest goes after the kernel (177, no premorph, 9.6 s): `_owners` about 5 s (16.4 million dot products per call, 630 calls), solve 3.8 s, other 0.8 s. With premorph (16.3 s): solve 9.2 s (262 full evaluations), `_owners` 5 s, premorph 2 s.

## D. The two PRs, concretely (item 3)

### PR 1: cleanups in `_cells`, results unchanged

- Files: `src/carto_flow/voronoi_cartogram/sphere.py` (about 25 lines changed), `tests/test_voronoi_sphere.py` (1 test).
- Changes: take `shapely.get_parts(land)` and the `STRtree` out of `_cells` (a small cache keyed on the land object or passed in from `_solve_exact`); build the cell once as a polygon instead of 8 octant pieces plus `union_all`. Measured share of a single-cell evaluation: 14 % (parts and tree) and 18 % (`union_all`) at best, about 1 s of 35 s on the 177 case; the one-polygon cell is the part with risk (octant seam at longitude 180 and the pole rings are what the 8 pieces avoid), so it may be dropped if it does not pay.
- Tests: the existing sphere tests; one that `_cells` gives the same cells with and without the cache (areas to 1e-12).
- Risk: the cache must not outlive a changed land (key on `id` plus the geometry itself, or an argument).
- Before/after: cell areas and Hessian of the 177 start state identical (`np.array_equal`), final result of the 177 premorph run identical to 1e-12; timing of `_cells` full and single.
- Honest value: 3 % of the 177 run. It becomes irrelevant after PR 2 (the shapely cells are built once per solve). Recommendation: skip PR 1 if PR 2 goes ahead; if PR 2 does not, PR 1 is the only change worth making.

### PR 2: the kernel

- Files: `voronoi_cartogram/_sphere_kernels.py` (+about 330 lines: authalic map and spherical triangle, ring areas, `cell_land_area` with the crossing scan and the Hessian flags, land preparation arrays, the numba loop over cells), `voronoi_cartogram/sphere.py` (about +60, -20: a small `_Land` prepared once per solve with its arrays, `evaluate` and the single-cell fit go through it, shapely cells built once at the end of each solve; `_cells` stays for that and for the final output), `tests/test_voronoi_sphere_kernel.py` (about 150 lines), CHANGELOG (performance, no result change beyond the area measure).
- Tests: (1) partition: sum of the cell areas equals the land area for random generator sets with weights, including generators at the poles, cells across longitude 180, 1e-9 relative; (2) agreement with the shapely cell area to 2e-3 relative for cells above 1e-3 sr and to a finer shapely reference (0.05 degrees) to 1e-4; (3) land with holes and multipolygons across 180 (two boxes touching at 180, a ring with a hole); (4) whole-earth land and a land band over all longitudes; (5) single region, empty cells, zero weights through the pipeline; (6) the Hessian equals the current one to 10 % on the diagonal and has zero row sums; (7) ellipsoid measure against `geodesic_area` of the polygon built at a fine step; (8) end-to-end: area errors of the 177 premorph run below the tolerance.
- Risks: (a) solver path (the 262 versus 126 evaluations, and the Falkland cell that stops at 1.4 % in one input: see E); (b) numba compile time of the new functions (first call; cached like the others); (c) memory of the crossing buffers (fixed 4096 per edge in the prototype: needs growth or a guard); (d) the land is flattened at 0.5 degrees; (e) an unpolished corner: the cap and chunk culling tests use a radius below 1.5 rad.
- Before/after: for the 177 (with and without premorph), 100, 50, Europe, Africa: wall time, evaluation counts, area errors (kernel measure and `geodesic_area` of the delivered cells), cells side by side with the input outline (they should be indistinguishable: the cell positions differ by the solver path only).

### Optional third item (numba driver over cells; `_owners` pruning)

- The driver is small and is measured: `kdrv.py`, 68 lines, no extra code beyond what PR 2 needs. Per call, 177 cells at the start state: full evaluation with Hessian 29-31 ms (python-driver version 40-43 ms, current 114-146 ms), without Hessian 20-23 ms, single cell 0.15 ms (0.24 ms python driver, 0.91 ms current). The planes of a single-cell fit are cut to the planes that bound the cell before the kernel (the same set `shared_edges` finds): 0.20 to 0.115 ms in the kernel. In the pipeline the driver is worth 1.2x on the 50 and 100 subsets over the python driver (8.0 s to 6.4 s, 5.6 to 4.0 s). It belongs in PR 2.
- `_owners` pruning is not prototyped. After the kernel it is the largest item of the 177 run (5 s of 9.6 s without premorph, 5 s of 16 s with). The call is argmax of the dot products of 92 697 samples with 177 weighted generators: exact pruning is not a kd-tree (the weights make it a power diagram in a lifted space), so candidates would be the previous owner and its Delaunay neighbors with an exact pass every few steps. Estimate: 3 to 10x on `_owners`, so 177 no premorph from 9.6 s to about 5 s, premorph 16 to 12 s; about 50 lines, a separate PR with its own tests (the owners must equal the brute force result at the checks). Worth it, after PR 2.

## E. Which measure reports the errors (item 4)

Why the question arose: in the pipeline the reported `area_errors` come from `_ellipsoid_area` of the final shapely polygons only for `unrefined` (the first solve) and when the ellipsoid refinement is rejected. When the refinement is accepted, which is the usual case, the reported shares are the ones the solve itself measured (checked: for the 100 and 177 inputs, reported error equals the solver's `share` to all digits). So "keep shapely's" would mean a polish pass on a measure that is worse; there is no reason for it.

What the delivered polygons are: `_cells` builds the exact cell (great-circle edges) as points every 0.5 degrees of arc, joined by straight lon/lat segments, intersected with the land polygon (its vertices as they are). On the 177: 30 755 vertices in total (median 61 per cell, max 3 899). The area of the delivered polygon is therefore not the exact area of the cell, and near the poles lon/lat chords between points 0.5 degrees of arc apart (several degrees of longitude) are far from the arc.

Measured on the 177 start state (`t13.py`, `t14.py`), relative difference to `geodesic_area` of the delivered polygon (the package's own measure of a polygon; sr = m^2 / R^2):

| area | median | p95 | max | cells above 1e-3 sr, max | 5 cells below 1e-4 sr, max |
|---|---|---|---|---|---|
| kernel (exact) | 4e-7 | 1e-4 | 1.9e-2 | 1.2e-4 | 1.9e-2 |
| current `_ellipsoid_area` (0.5-degree polygon, planar) | 1.3e-5 | 3.0e-4 | 1.5e-3 | 1.1e-3 | 6.9e-4 |

The kernel is closer in the bulk; the five tiny cells (Fr. S. Antarctic Lands 1.6e-5 sr, Falkland Is. 2e-7, Antarctica 1.4e-4, among them) differ 1 to 2 %. For the first of these I checked which side is right: the shapely area of the delivered polygon converges to the kernel's as the step is made finer (1.5696e-5 at 0.5 degrees, 1.6004e-5 at 0.05, 1.6007e-5 at 0.005, kernel 1.5998e-5), so the 0.5-degree polygon is 2 % too small and the kernel is exact; `geodesic_area` of the finer polygon still differs by about 1 % for the polar pieces of that cell, which I did not resolve (it is the convention for the edges of the land near the pole, lon/lat-straight in the solve versus geodesic in `geodesic_area`).

Option (b), building the delivered polygons finer (the step of `ring` in the final `_cells` call only), kernel versus `geodesic_area` of the delivered polygon:

| cell step | vertices (177) | build time | median | p95 | max (cells above 1e-3 sr) | max (5 tiny cells) |
|---|---|---|---|---|---|---|
| 0.5 degrees (now) | 30 755 | 0.33 s | 4.2e-7 | 9.6e-5 | 1.2e-4 | 1.9e-2 |
| 0.25 | 36 544 | 0.17 s | 8.9e-8 | 1.4e-5 | 1.8e-5 | 1.3e-2 |
| 0.1 | 53 878 | 0.19 s | 3.0e-8 | 2.3e-6 | 2.2e-6 | 1.3e-2 |
| 0.05 | 82 784 | 0.31 s | 2.5e-8 | 2.1e-6 | 2.1e-6 | 1.2e-2 |

Recommendation: (a) plus a modest (b). The reported error is the kernel's exact area of the exact cell (what the solve optimizes, no second measure, no polish pass); say so in the docstring. Build the delivered cells at 0.1 degrees: 1.75 times the vertices (31 k to 54 k on 177 countries, 0.2 s), and the polygon's own area (as `geodesic_area` or the planar measure gives) then agrees with the reported one to 2e-6 at p95 and for every cell above 1e-3 sr, instead of 1e-4 at p95. Tiny polar cells stay a percent apart, from the edge convention near the pole, not from the resolution; mention it. (c) is dominated: it spends the gain to improve agreement with a measure that is the less accurate of the two.

An open point in the kernel solve itself, not the measure: with the kernel one input (100 random countries without premorph) stops with the Falkland cell (target 6e-7) at 1.41 % against 0.08 % for the current code (other cells and the mean are fine: mean 0.019 %); the kernel and shapely area curves of that cell agree and are smooth, so this is the solver (a fit tolerance and the stall rule on a cell with a window of 1e-3 in `w`), and appears in either code in other inputs; to be looked at in PR 2 before merging.

## Decisions for the user

1. PR 2 (kernel with the numba driver) first, PR 1 skipped (its value is inside PR 2) unless you want PR 2 delayed: yes/no?
2. Report the kernel's area, document it, and build the delivered cell polygons at 0.1 degrees (about 1.75x vertices, no extra time): yes/no? Alternative: keep 0.5 degrees and accept 1e-4 (p95) between the reported area and the polygon's measured area.
3. `_owners` pruning as a third PR after PR 2 (about 50 lines, 3 to 10x on a step that is 30 to 50 % of the 177 run afterwards): yes/no?
4. The Falkland-cell stall (1.4 %) belongs to PR 2's acceptance: it must not be worse than the current code on the ladder; agree?
