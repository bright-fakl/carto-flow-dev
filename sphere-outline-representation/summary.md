---
title: One pole-free representation of region outlines on the sphere (issue 417)
description: Inventory of the special cases for the poles and longitude 180, what unit vectors with a tracked inside would and would not fix, the edge definition, costs, and a staged path. No implementation.
kind: exploration
status: led-to
issue: 417
topic: flow
project: carto-flow
date: 2026-12-23
related: sphere-hole-poles, sphere-equal-vertices
closed: 2026-12-26 18:20
---

## Result

- The flow cartogram's stored state is already nearly pole-free. A ring holds its boundary only, without edges along a pole or longitude 180, and vertices move as unit vectors. Storing unit vectors instead of (longitude, sin latitude) changes little.
- The defects come mostly from **leaving** that state: results, animations and the next step of a workflow get closed plane polygons, and the next step parses them back.
- With edges straight on the grid, unit vectors alone are **not** pole-free. An edge jumps to the other side of the pole when its longitude difference passes 180 degrees. Only great-circle edges remove this.
- Recommendation: do not convert the representation now. Make the ring state the only internal form and flatten only at output, fix the two local defects, and decide unit vectors with great-circle edges together with the grid study (issue 418).

Measured on main at `e3e7cad`, bundled world data (176 countries, 289 rings, 13,873 boundary vertices), `projection="sphere"`, `pop_est`, unless stated. Scripts are in `scripts/`.

```python
options = MorphOptions(show_progress=False)
morph = create_flow_cartogram(world, "pop_est", options=options, projection="sphere")
```

## Inventory of special cases

Line counts are whole functions; some also do other work. Total about 1,000 lines.

| Group | File: functions | What it does | Lines |
|---|---|---|---|
| Closing rings into plane polygons | `flow_cartogram/sphere_rings.py`: `_emit`, `_blocked`, `_closed`, `_free_meridian`, `_with_holes_around_pole`, `_is_band` | Adds the edges along a pole line, chooses where they start, turns a region around both poles into a band with a hole | 167 |
| Continuity of x and inside | `sphere_rings.py`: `_wrap`, `_step`, `_chain`, `_turns`, `_closing_x`, `_same_turn`, `_ring_areas`, `coords` setter | Keeps x continuous along a ring, counts turns around the earth, picks the closure pole, counts whole spheres | 106 |
| Reading polygons into rings | `sphere_rings.py`: `_clean`, `_clean_indices` | Removes pole runs and antimeridian cuts, restarts rings around a pole at the vertex nearest to it | 70 |
| Plane in and out | `geo_utils/plane.py`: `to_plane`, `from_plane`, `_check_rings` | Longitude and latitude to the plane and back | 70 |
| Longitude and latitude output | `geo_utils/sphere.py`: `_convert`, `_convert_polygon`, `_lonlat_ring`, `_ring`, `_wrap`, `_gap`, `_join`, `wrap_longitudes` | Vertex on a pole, closure around a pole, cut at longitude 180 | 183 |
| Landmarks | `flow_cartogram/sphere_landmarks.py` | The same for landmark lines and polygons | 77 |
| Neighbors across longitude 180 | `geo_utils/components.py`, `symbol_cartogram/layouts/_sphere.py` (`seam_shifted`, `_with_seam_neighbors`), `layouts/tiles/_on_sphere.py` | Tests copies of the regions shifted by one turn | 103 |
| Plot and animation cuts | `geo_utils/view.py`, `globe.py`, `symbol_cartogram/visualization.py` | Cuts at the edge of a view, horizon, antipode, interpolation across 180 | 246 |

By method:

- **Flow** holds rings in the plane and uses the first six groups. Pull request 416 (open) adds a second pole choice for folded rings.
- **Voronoi** computes with unit vectors and great circles already. Its special cases are input wrapping and output (cell outlines through a pole, about 40 lines in `_sphere_kernels.py`).
- **Tile and symbol layouts** place with unit vectors. Their cases are the output conversion and the neighbor tests across longitude 180.
- **Plotting and animation** work on the flattened result.

## Defects

| Defect | Source | Would the proposed representation prevent it? |
|---|---|---|
| Folded ring over a pole read as around both poles; run lost | issue 406, pull request 416 | Yes, but tracking the area by continuity is enough, without unit vectors (prototype below) |
| Long runs still raise after 416 | issue 406 | **No.** The states are diverged; see below |
| A part a few meters across read back as the whole globe | report sphere-hole-poles | Not by itself. A rounding error in the sign of the area; see below |
| Animation raises: a ring stops going around a pole and loses its three closure vertices | issues 274 and 410 | Yes, if the animation interpolates rings and closes each frame. Today's ring state already allows that |
| Ring start moves between chained morphs; wrong frames, no error | issue 410 | Yes, if the state is carried. It comes from parsing polygons back, not from the coordinates |
| Returned geometries have different vertex counts | issue 410 | **No.** It comes from adding vertices by edge length at output |
| Vertices could not pass a pole; regions from pole to pole stayed pinned | pull request 265 | Already fixed |
| Vertex on a pole converted to the wrong longitudes | issue 357, pull request 368 | **No.** It is in the conversion from a user's projection |
| Hole around a pole lost by `to_lonlat(split=False)`; shared borders split differently | pull request 301 | **No.** Output code |
| Longitudes 0 to 360 in the Voronoi cartogram | pull request 305 | **No.** Input polygons still have to be read |
| Animation frames off the map, interpolation across 180, antipode of a view | pull request 404 | Interpolation across 180: yes. View cuts and antipode: **no** |
| Regions collapsed to a point rejected | issue 359 | **No.** Not a pole problem |
| Thin hole collapsed by rounding at the cut | CHANGELOG | **No.** Output code |

## Proposed representation

A region is a set of rings of unit vectors, without closure edges, with the region on the left of each ring. "Inside" needs one more number per ring: a closed curve on a sphere has two sides, and the signed area from the vertices is known only up to a whole sphere (4π).

- **Definition.** area = (area from the vertices, modulo 4π) + 4π k. The integer k is chosen once from the input and then follows the area by continuity. This is what `SphereRings.whole` does today.
- **Area without closure.** `sum((1 - (z_a + z_b) / 2) * wrapped dlon) mod 4π` needs no pole edges, turn count or pole choice. It agrees with the current areas on all rings to 4e-7 km². So the closure is needed to rasterize and to build polygons, not for areas.
- **Deformation.** It is correct while the true area of a ring changes by less than half a sphere per step.
- **Folding.** A self-intersecting ring has a winding number per point, fixed up to a constant by the same k. The area stays defined, but the flattened polygon is invalid, as in the plane.
- **Input.** Longitude and latitude polygons carry no k. It must still be guessed from the orientation and the cuts, so the reader (`_clean`, `_check_rings`, `wrap_longitudes`) stays.
- **Precision.** Stored as sin latitude, positions within about 10 cm of a pole are not resolved, and input within about 9 m is put on the pole. Unit vectors remove this. No reported defect comes from it.

### Prototype: tracked area

The pole choice was replaced by "take the area nearest to the last one, never raise".

| Case | current code | tracked area |
|---|---|---|
| Default run, world GDP, grid 64 | returns | identical geometries |
| Four 10-degree blocks at 65-75 N, weights 1, 1e5, 1, 1, grid 32 | raises | returns, same areas as pull request 416 |
| Issue 406, grid 64, `component_scaling="flow"`, 3500 iterations | raises | "completes" with mean error 2140 % |
| Issue 406, grid 64, no component scaling | raises | "completes" with mean error 890 % |

In the last two rows (run on the branch of pull request 416), ring areas leave the range 0 to 4π from iteration 1412 and 1698 on, rings count up to 5 whole spheres, and the returned state is useless. A representation that never raises hides the divergence; it does not solve it. Ending such a run with its best iterate (option A of the report sphere-hole-poles) is still needed.

### Prototype: tiny part read as the whole globe

Three points a few meters apart at 84.8 S:

| Signed area of the ring, oriented counterclockwise | m² |
|---|---|
| current formula (sums `y * dx` with y near the radius of the earth) | -0.0059 (wrong sign) |
| the same formula with the first vertex's y subtracted | +0.0000088 |
| unit vectors | +0.0000088 |

The negative sign makes the reader set k = 1, the whole earth. Subtracting a reference value fixes this case without a new representation. A ring of zero area also needs a tolerance, so that only a clearly negative area means "everything but".

### Prototype: polygons parsed back

Rings read, written as polygons and read again, without any movement:

| State, route | vertices | rings | rings with another first vertex |
|---|---|---|---|
| input, plane polygons | 13,873 → 13,873 | 289 → 289 | 1 |
| input, longitude and latitude | 13,873 → 43,583 | 289 → 289 | 10 |
| morphed, plane polygons | 13,873 → 13,875 | 289 → 290 | not comparable |
| morphed, longitude and latitude | 13,873 → 43,850 | 289 → 286 | not comparable |

## Edge definition

Three definitions are in use in the flow cartogram today:

| Where | An edge is |
|---|---|
| areas and output (`_ring_areas`, `from_plane`) | straight in (longitude, sin latitude) |
| density rasterization on the grid | straight in (longitude, latitude) |
| centers of landmasses (`unit_vectors`), Voronoi, tiles | a great circle |

The differences are small except near a pole:

| Difference from straight in (longitude, sin latitude) | input | after the morph |
|---|---|---|
| Edge length, median / maximum | 54 / 111 km | 44 / 856 km |
| Midpoint, great circle: 99th percentile / maximum | 0.30 / 1.1 km | 1.3 / 6.2 km |
| Midpoint, straight in latitude: 99th percentile / maximum | 0.26 / 1.0 km | 0.97 / 4.8 km |
| Country area, great circle: median / 95th percentile / maximum | 0.003 / 0.04 / 0.11 % | 0.013 / 0.21 / 5.5 % (Antarctica) |
| Country area, straight in latitude: median / 95th percentile / maximum | 0.001 / 0.01 / 0.04 % | 0.003 / 0.04 / 0.44 % (Antarctica) |

These compare the same vertices under different edges. A morph with great-circle edges was not run. A grid cell at the default resolution is 156 km, so rasterizing great-circle edges as straight ones is accurate enough except within a few degrees of a pole.

Near a pole the choice is not a small difference. The first ring below has its second vertex moved from longitude 170 to 190. The straight edge flips to the other side of the pole and the area jumps by about 1 million km²; the great-circle edge moves continuously.

![A three-vertex ring near the South Pole with straight and great-circle edges, and its area against the longitude of the second vertex](pole_edge.png)

| | Straight on the grid (now) | Great circle |
|---|---|---|
| Continuous across a pole | no | yes (undefined only for opposite endpoints) |
| Results | unchanged | areas change as above; morph trajectories change |
| Flattening for the grid and output | exact | add vertices along edges, or accept the error above |
| Area kernel, 300 iterations | 19 ms | 72 ms |
| Fit with a cubed-sphere or icosahedral grid | edges are not straight on the faces | straight on the faces in gnomonic coordinates |

## Effort, results, run time

Estimates from reading the code, not measured by implementation.

| | Unit vectors now, longitude-latitude grid | Ring state as the only internal form |
|---|---|---|
| Removed | about 100 to 150 lines (turn counting, continuous x, pole choice) | the parsing of own output between steps; a few dozen lines |
| Added | about 200 to 300 (area kernel, moves, landmarks, prescaling, edge subdivision, tests) | about 200 to 300 (state in history and results, animation flattening, saving) |
| Stays | closure for the grid and output, input cleaning, output conversion | all flattening code, in one place |
| Results | rounding only with straight edges; as the table above with great circles | single morphs unchanged; chained morphs change slightly |
| Run time | area kernel +0.05 s on a 0.6 s run of 300 iterations (about 9 %) with great circles | unchanged |

A larger reduction (about 250 lines: `_emit`, `_blocked`, `_closed`, `_free_meridian`, `_with_holes_around_pole`) needs a grid without a longitude-latitude seam, or a rasterizer that accepts rings around a pole. Unit vectors do not give it. The closure itself is under 1 % of the run time.

## Migration path

1. **Local fixes, no design choice.** Area of tiny rings (subtract a reference value, add a tolerance). Keep the first vertex of each ring (report sphere-equal-vertices). Decide what a diverged run returns.
2. **Ring state carried, not re-read.** Sphere results and their history keep the rings (vertices, offsets, exterior flags, whole spheres). Workflow steps take them over. Polygons are built when asked for. `to_plane` then only reads user input.
3. **Animation on rings.** Interpolate ring vertices and flatten each frame. This settles the closure part of issue 410.
4. **With the grid decision (issue 418).** If a cubed-sphere or icosahedral grid is adopted: unit vectors and great-circle edges, flattened per face, and the pole closure leaves the flow cartogram. Stage 2 makes this a change of one module's inside. If the longitude-latitude grid stays, convert to unit vectors only if a defect needs it.

## Recommendation

Do stages 1 to 3 and defer the conversion to stage 4. "One representation, flattened only for the grid, output and plots" is the principled part of the proposal, and it holds with the current coordinates. Unit vectors pay off with great-circle edges, and great-circle edges pay off most on a grid where they are straight.

The argument for converting now: straight edges are a real singularity at the poles that stages 1 to 3 keep. It was not found to cause any reported defect, and it needs edges that span nearly 180 degrees of longitude.

## Not covered

- No morph with great-circle edges or unit-vector storage was run; effects on convergence are unknown.
- Voronoi, tile and symbol code was inventoried, not prototyped.
- The inventory of defects comes from issues, pull requests and the CHANGELOG; defects found and fixed without any of these are missing.
