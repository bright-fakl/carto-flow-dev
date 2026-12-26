---
title: The new map model with today's grid solver
description: Points and borders on plane and sphere as the state of the flow cartogram, with the existing grids and solvers. Prototype measured against the library for areas, speed, crossings, repair, poles and saving, with stages for adoption and the relation to 3.0.0.
kind: proposal
status: led-to
topic: flow, infra
project: carto-flow
date: 2026-12-23
related: sphere-clean-slate-design, sphere-map-model-design, sphere-outline-representation, sphere-equal-vertices, sphere-grid-study
inputs: bundled world countries, US states and US counties; prototype code only, the library is unchanged
closed: 2026-12-26 18:20
---

## Overview

**The combination works, and for the flow cartogram it is worth having.** The map is stored as points and borders, as in the
[clean-slate design](../sphere-clean-slate-design/). The grid, the solver and the step rules stay those of the library.

- **Same cartograms as today.** On US states and counties, the same number of steps and the same errors. On the world, nearly the same.
- **Crossings can be repaired on the globe too**, which the library cannot do today. In 24 of 25 test runs with repair, none were left. The exception has 4 crossings
  that landmass scaling makes before the flow starts.
- **Pole and longitude-180 handling shrinks to one function** when the borders are put on the grid, plus reading and viewing.
- **All states have the same points**, and saving is lossless.
- **Speed:** about half of today's run time for small maps, 15 to 25 % less for the counties.
- **It does not make areas more accurate.** That limit comes from the grid cells and stays.

![World input, library today, and the map model with the same solver](maps.png)

*World without Antarctica by population, grid of 512 cells. The two results look the same, which is the intention.*

**Recommendation:** adopt it for the flow cartogram, in stages. The first stages add to today's code and fit 3.0.0. Do not rewrite the
other cartogram types for it. Details under "Adoption".

## How it works

```
points on the plane or the globe, borders between them
   |  1. density of each region = value / area
   |  2. put the borders on the grid            <- the only step that knows poles and longitude 180
   v
grid --- 3. solver of today (FFT; on the sphere FFT + one system per wave) ---> velocity on the grid
                                                                                 |
points move  <--- 5. add the step, put back on the globe <--- 4. look up at each point
```

| Step | Plane | Sphere |
|---|---|---|
| Point | (x, y) | unit vector (x, y, z) |
| Area of a region | sum over its edges | the same with spherical triangles |
| Grid | today's, with margin | today's longitude and latitude cells |
| Solver | today's | today's |
| Velocity lookup | today's, between 4 cells | today's; near a pole it uses the cells on the other side. Returns a direction in space |
| Move | add | add, then scale back to the globe |

### Putting borders on the grid without closing them

Today each region is made into a closed flat outline and then filled into the grid. Around a pole that needs extra edges along the pole line, a
choice of where they start, and a separate case for regions around both poles.

The model needs none of this. Go up a column of the grid from the south. Each time a border is crossed, the density changes by the
difference between its two sides. So the grid is filled from the borders alone, in any order.

- **Longitude 180:** the column number wraps around. Nothing else.
- **A region that contains a pole** has no special treatment. Which density applies at the south pole is not even needed:
  it shifts the whole grid by a constant, and the solver removes the average.
- **A point exactly on a pole** has no longitude. It is given longitude 0, and its edges run along the pole to the longitude of their other end.

Checked with 200 turned worlds, among them a border point exactly on the north or south pole and a border running over the pole: the covered area
agrees with the exact land area to 0.015 %, and no cell is below 0 or above 1.

**What stays elsewhere:** the lookup next to a pole (in today's code already), reading files, and drawing or exporting. A border on the globe still
has two sides, so a region needs its area to be known up to a whole globe. The prototype takes the value between zero and a
whole globe. A region that shrinks away and turns inside out could then be read as the whole globe; following the area from step to step, as today, prevents this and must be kept.

### What an edge means

The model says: the shortest path. The library today draws edges straight in longitude and latitude on the grid, and measures areas with edges
straight in the equal-area plane. For short edges this makes no difference. For long ones it does:

![A triangle around the pole: shortest paths and straight in longitude and latitude](edge.png)

| Shape (own points only) | covered area, straight in lon/lat | shortest paths |
|---|---|---|
| triangle around the pole, corners at 60° N | +118 % | +0.1 % |
| edge running exactly over the pole | −43 % | +0.1 % |
| corner on the south pole | +17 % | +0.04 % |
| square of 40° × 20° | +3 % | 0.00 % |
| square of 2° × 2° | +0.04 % | +0.04 % |

**So a straight edge on the grid would reopen a pole defect, and it is not needed.** The latitude of a shortest path at a given longitude has a simple formula. The
grid step evaluates it at every column. The cost is small, because most edges lie within one column.

Honest limit: this makes the density right for the shape as defined. It does not make flow results better on ordinary data. With the world simplified to 1° or 3°, 168 to 171 of 175
regions ended within 10 % with shortest paths, and 169 to 172 with straight edges.

### Which grid for the sphere

The longitude and latitude grid of today. The [grid study](../sphere-grid-study/) found no better one, and the pole problems came from closing outlines, not from the grid. With this
model a different grid would need only a new version of step 2 and of the lookup.

## Measurements

The prototype repeats the library's loop: same grids, solvers, step sizes, stopping and stall rules, and error definition. Default options. Times include reading the
data, measured on the second run. Crossings are pairs of crossing edges, counted the same way for both on the points each returns.
On the sphere the library adds points at output, which hides some crossings; the count on its own points is in brackets.

| Data | Grid | Method | time | steps, status | average / largest error | crossings |
|---|---|---|---|---|---|---|
| US states, plane | 256 | library | 0.23 s | 112, converged | 0.20 / 0.8 % | 0 |
| | | model | **0.10 s** | 112, converged | 0.20 / 0.8 % | 0 |
| US states, sphere | 1024 | library | 1.10 s | 101, converged | 0.58 / 6.4 % | 0 |
| | | model | **0.55 s** | 101, converged | 0.58 / 6.4 % | 0 |
| world, 175 countries | 256 | library | 0.87 s | 500, not converged | 3.6 / 977 % | 0 (1) |
| | | model | **0.48 s** | 500, not converged | 3.6 / 979 % | 1 |
| | 512 | library | 1.08 s | 500, not converged | 2.1 / 314 % | 6 (13) |
| | | model | **0.73 s** | 500, not converged | 2.1 / 312 % | 13 |
| world, all 177 | 256 | library | 0.93 s | 500, not converged | 7.6 / 17,700 % | 2 (62) |
| | | model | **0.54 s** | 500, not converged | 7.6 / 17,700 % | 57 |
| | 512 | library | 1.11 s | 500, not converged | 5.8 / 5,700 % | 4 (85) |
| | | model | **0.64 s** | 420, stalled | 7.0 / 9,500 % | 54 |
| US counties, plane | 1024 | library | 5.2 s | 500, not converged | 28 / 4,500 % | 21 |
| | | model | **3.9 s** | 500, not converged | 28 / 4,500 % | 21 |
| | 2048 | library | 14.1 s | 500, not converged | 180 / 33,000 % | 17 |
| | | model | **12.1 s** | 500, not converged | 180 / 33,000 % | 17 |

- **Why it is faster:** neighbors share points, so there are fewer to move, and moving in space needs fewer conversions than moving in the equal-area plane and
  back. The solver takes the same time.
- **The one visible difference** is the world with Antarctica at grid 512. Antarctica shrinks to a sliver smaller than a cell; small differences then decide whether the stall rule stops
  the run. Without the stop (repair run below) the average error is 6.0 %.

### Crossings and repair

Repair works like `validity="repair-crossings"`. Each time the velocity is renewed, crossing edges get a point in the middle of the input edge, and this point
is replayed through all earlier steps. The code is the same for both surfaces.

| Data | Grid | before | after repair | points added | time with repair | library with repair |
|---|---|---|---|---|---|---|
| US states | 256 | 0 | **0** | 0 | 0.30 s | 0 crossings |
| world, 175 | 256 | 1 | **0** | 4 | 1.1 s | not supported on the sphere |
| world, 175 | 512 | 13 | **0** | 23 | 1.5 s | not supported on the sphere |
| world, all 177 | 256 | 57 | **0** | 95 | 1.6 s | not supported on the sphere |
| world, all 177 | 512 | 54 | **0** | 232 | 1.9 s | not supported on the sphere |
| world simplified to 1° (1,786 points) | 256 | 25 | **0** | 74 | | not supported on the sphere |
| world simplified to 3° (865 points) | 256 | 35 | **0** | 80 | | not supported on the sphere |
| US counties | 1024 | 21 | **0** | 40 | 8.8 s | 0 crossings, 11.0 s |
| US counties | 2048 | 17 | **0** | 37 | 18.7 s | not measured |

This meets the criterion set for the flow without a grid (no worse than today, repairable during the run), which that method did not meet. The difference: the grid gives neighboring points a
smooth velocity, so more points help. On the grid, crossings come only from straight pieces between points that lie too far apart.

### Poles and longitude 180

The world was turned so that a pole falls on a chosen place, computed on grid 256, and turned back.

| Pole at | model: average / largest error, crossings, after repair | library |
|---|---|---|
| unturned | 3.6 / 980 %, 1, 0 | 3.6 / 980 %, 0 |
| inside China | 2.0 / 490 %, 2, 0 | 2.0 / 490 %, 6 |
| inside Germany | 3.7 / 1,180 %, 0, 0 | 3.7 / 1,180 %, 0 |
| exactly on a border point | 3.8 / 1,290 %, 2, 0 | 3.8 / 1,290 %, 6 |
| on the middle of a border | 3.4 / 460 %, 2, 0 | 2.5 / 460 %, 6 |
| in Kansas | 4.3 / 1,250 %, 0, 0 | 4.3 / 1,250 %, 0 |
| near the coast of Portugal | 3.8 / 1,330 %, 0, 0 | 3.8 / 1,330 %, 0 |

- **The library handles these cases too.** Its pole defects appear with coarse outlines and with regions that shrink to slivers: with the world simplified to 1° and the pole in China it stops with an
  error ("a hole has come to enclose both poles"). The model completes that run: 170 of 175 regions within 10 %, 27 crossings, 0 after repair.
- **Turning the globe still changes the result**, by a median of 26 to 52 km and at most 250 km, because the cells lie elsewhere. The flow without a grid did not have this
  (median 1 to 4 km). A model cannot remove it.

### Points, saving, files

| Check | Result |
|---|---|
| All states have the same points, also after repair | yes: states 23,625 in all 13 recorded states; world with Antarctica 10,459 in all 51 |
| Replaying the recorded steps gives the result | bit for bit |
| Frame halfway between input and result | 0 crossings (states, and world after repair) |
| Save and load | bit for bit; 1.1 MB for the world with input and result, a few milliseconds |
| The library's save and load (JSON), world on the sphere | coordinates not bit for bit equal; 2.5 MB |
| Through a GeoPackage in longitude and latitude | areas within 0.5 % (worst region), 14 points more, from the cuts |
| Library: points in input, state, output, state of a second step | 13,160, 13,160, **42,239**, 42,216 |

In the last row the output adds points by edge length, so a second step starts with three times as many. In the model the second step starts from the state.

### Options

| Option | With the model | Tested |
|---|---|---|
| `Dx`/`Dy`, tensors, velocity `Smooth` | unchanged; they work on the grid | same largest errors (9.9, 9.5, 7.0 %) and 0 crossings, as the library |
| `BoundaryDecay` | unchanged | 1,228 crossings, library 1,071. **Repair removes all**, with 2,898 points |
| `BoundaryNormalDecay` | unchanged | 725, library 803. Repair removes all, with 2,232 points |
| `DensityBorderExtension`, custom density modulators | unchanged; the mask of land cells comes from the same grid step | largest error 7.5 %, library 4.5 %: the prototype's mask treats border cells differently |
| `"prescale"` | works before the flow | converged; 4 crossings left, made by the scaling itself. Library: 12 |
| `"flow"` (landmass scaling) | should work: it needs the region of each cell and the coast, both available from the borders | **not tested** |
| Landmarks | points and lines move with the same lookup | world: 5,298 of 5,310 points on land stay in their country, 5 points at sea end on land |
| Modulators on the sphere | not supported today; the model does not change that | |
| Ladder of grids, `"auto"` | unchanged in the plane | not tested |

## Gains and losses

| | Library today | Model with grid | Clean slate, without a grid |
|---|---|---|---|
| Area accuracy | limited by cells | the same as today | nearly exact |
| Time, states / world / counties | 0.23 / 0.87 / 5.2 s | **0.10 / 0.48 / 3.9 s** | 0.5 / 0.8 / 10.6 s |
| Crossings after repair | 0 in the plane; no repair on the sphere | **0 on both** | many left on world and counties |
| Same points in all states | not on the sphere | yes | yes |
| Lossless save | not on the sphere | yes | yes |
| Pole and 180 in the computation | several functions, about 340 lines | one function, and the lookup | none |
| Result depends on where the poles are | yes | yes | hardly |
| Density image for modulators | yes | yes | no |
| One code for plane and sphere | separate | one loop; two grids and two solvers | one formula |

The 340 lines are the first three groups of the inventory in the [outline study](../sphere-outline-representation/).
That study and the [map model study](../sphere-map-model-design/) expected that outlines must still be closed along a pole to fill the grid. They need not be, as shown above.

## The other cartogram types

| Type | Effect | Advice |
|---|---|---|
| Voronoi | already computes in space with shortest paths. A flow result could be passed on without conversion | adapt the input only |
| Symbols, tiles | place shapes with positions in space already | adapt the input only |
| Noncontiguous, splits, dots | work per region in a flat view with Shapely | leave as is |
| Compaction | needs shared borders, which the model has; works in the plane today | leave, possible later |
| Plots, animation, globe | draw from flat polygons made by a view | animation should blend the points, then make the view |

## Adoption

Sizes are estimates, without tests. They are based on the prototype (about 200 lines for the flow loop, grid step and repair) and on the size of today's files.

| Stage | What | Lines | Results change? | User sees |
|---|---|---|---|---|
| **1. Keep the state** | results on the sphere carry their rings; the next step, animation and save use them instead of the output polygons | 500 to 800 (from the [map model study](../sphere-map-model-design/)) | no | animations of sphere results work; lossless save; no growth of points |
| **2. Repair on the sphere** | the crossing test in six flat views of the globe, and replay with the sphere step, in today's repair code | 300 to 500 | only if switched on | `validity="repair-crossings"` on the sphere |
| **3. Grid from borders** | replaces closing outlines when filling the grid | 150 new; about 100 removed, closing stays for output | below 0.1 % in average error | none by itself |
| **4. One state for both surfaces** | shared points and borders in the loop, landmarks, scaling and repair | 1,000 to 1,500 touched, about 400 removed | rounding only in the plane | faster |
| **5. Shortest-path edges** | areas and grid use them; long input edges get marked support points on reading | 200 to 300 | yes, for long edges on the sphere | coarse outlines near a pole are right |
| **6. Other types take the state** | Voronoi, symbols and tiles accept it as input | 300 to 600 | no | chains without conversion |

**What can be done now.** Stages 1 and 2 do not need the new model. They work with today's rings and bring most of what a user notices. Stage 3 was tried inside today's code on the
world. Average errors changed by at most 0.013 percentage points, and it took 0.05 s longer per run. With all 177 areas at grid 512, today's ring bookkeeping stopped
the run with the "both poles" error. So stage 3 alone brings no gain and should come with stage 4.

**Relation to 3.0.0** ([master plan](../master-plan/)). The release waits for remaining features, the web tool, three audits and benchmarks.

- **Before 3.0.0:** stage 1, because it settles issue 410 and the file format; stage 2 if the owner wants it. Both before the audits.
- **After 3.0.0:** stages 3 and 4 together. They change the inside of the flow, not its use, so they fit a minor version. Doing them first would delay the release and repeat the audits of the flow.
- **To decide before 3.0.0:** stage 5 changes results on the sphere for long edges. If it is wanted, either include it in 3.0.0 or say in the documentation that the meaning of long edges may change.
- Pull request 416 (folded rings around a pole) stays useful until stage 4 replaces the code it fixes.

**When it is not worth it:** if better areas are the goal, or if all cartogram types must be rewritten at once. The gain is in crossings on the globe, equal points, saving, speed and less pole code, and
nearly all of it is in the flow cartogram.

## Not tested

- Landmass scaling with `"flow"`, landmark polygons, ladders of grids and the quadtree repair.
- Overlapping input regions: today a cell covered twice is limited; the prototype adds both.
- Following the area of a region through a whole globe (see above).
- The size estimates; only the prototype was written.

## Questions for the owner

1. Stage 1 before 3.0.0 (recommended)?
2. Stage 2, repair on the sphere, before 3.0.0 or after?
3. Stages 3 and 4 after 3.0.0 (recommended), or not at all?
4. Edges on the sphere: shortest paths (recommended), and if so, in 3.0.0?

## Reproduce

Scripts are in `scripts/`: `gridflow.py` (grid step, loop, repair), `flow_runs.py`, `counties_runs.py`, `pole_runs.py`, `coverage_check.py`, `edges_and_modulators.py` (argument `edge` or `mod`),
`save_and_landmarks.py`, `density_in_library.py`, `library_state.py` and `figures.py`. The other files are shared with the clean-slate design. They need carto-flow and its bundled
data. Two threads, shared machine; times vary by up to 20 %.
