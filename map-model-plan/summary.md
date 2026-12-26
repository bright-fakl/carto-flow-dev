---
title: Implementation plan for the map model
description: One design for flow, Voronoi, symbol and tile cartograms and compaction on plane and sphere, and the order of work before 3.0.0 in eight pull requests, with checks, removals, risks and decisions.
kind: proposal
status: led-to
topic: flow, voronoi, symbol, infra
project: carto-flow
date: 2026-12-24
related: sphere-map-model-grid, sphere-clean-slate-design, sphere-map-model-design, sphere-outline-representation, master-plan, map-model-step1-pr, map-model-step2-pr, map-model-step3-pr, map-model-step4-pr, map-model-step5-pr, map-model-step6-pr, map-model-step7-pr, map-model-step8-coast-share-pr, map-model-step8-compaction-overlap-pr, map-model-step8-compaction-pr, map-model-step8-crossed-pr, map-model-step8-docs-pr, map-model-step8-junction-pr, map-model-step8-pass-map-pr, map-model-step8-read-once-pr, map-model-step8-removals-pr, map-model-step8-voronoi-map-pr
inputs: carto-flow main after pull request 416; bundled world countries and US states; prototype code only, the library is unchanged
closed: 2026-12-26 18:20
---

## Short answer

- **End state:** the library keeps a map as points and borders, on a flat map or on the globe. Polygons are read once at the start and made once at the end. Flow, Voronoi and
  compaction take a map and return a map. Symbol and tile cartograms take a map and return shapes.
- **Work:** eight pull requests. The first four are in sequence (map, flow in the plane, flow on the globe, results). Voronoi, symbols and compaction can then run at the same time.
  The last one removes what is left of the old code.
- **The issues should be regrouped.** Done in number order, 419 would add a temporary state and file format that 420 throws away.
- **Checks made for this plan went well.** The grid can be filled from borders with the same result as today, compaction accepts the map, and runs that still stop with an error today finish.
- **Pull request 416** is replaced by the new flow on the globe. Its tests stay. **D-34** then has nothing left to decide.
- **Points:** the points of the input are never removed. Two things add marked points, and they add them to every state.

## The design

![Read, map, view, and the four users of the map](end_state.png)

| Part | What it does | What it must not know |
|---|---|---|
| **Map** | Points, and borders with the region on each side. Areas, landmasses, coast, crossings | longitude 180, poles, file formats |
| **Plane or sphere** | Length, area, step and middle of an edge. Two small sets of functions with the same names | which cartogram uses them |
| **Read** | Polygons to a map: joins cuts at 180 and at the poles, puts neighbors on the same points, reports bad input | cartograms |
| **View** | A map to polygons: for a table, a plot, a globe or a frame of an animation. Cuts where the target map has an edge | how the state was computed |

A run has **one list of borders and many states**. A state is only the positions of the points. So frames can be blended, a later step continues exactly where the last one ended, and a file holds the borders
once.

### Rules

1. **Edges.** In the plane, an edge is a straight line. On the globe, it is the shortest path between its two points.
2. **Points of the input stay.** They are not moved on reading, not merged unless identical, and not removed.
3. **Added points are marked** with the input edge they lie on and where on it. They can therefore be placed in every state.
   - *Reading* adds them on long edges. How long depends on the input, see "Points added on reading" below.
   - *Repair of crossings* adds them, as in the plane today.
4. **Area on the globe is followed from step to step.** An outline has two sides, so its area is known only up to one whole globe. At the start, the side is taken that matches the polygon in the file.
5. **Exports** contain the input points and the marked points, plus cuts at longitude 180 and at the poles. Cuts exist only in the exported polygons.

### Each cartogram type

| Type | Takes | Returns | Changes inside |
|---|---|---|---|
| Flow | map | the same borders, new positions | one loop for plane and globe; two grids and two solvers as today |
| Voronoi | map | a new map (the cells) | input only; on the globe it already computes in space |
| Compaction | map | a new map | uses the borders of the map instead of finding them again |
| Symbols, tiles | map | shapes | input only |
| Noncontiguous, splits, dot density | map | shapes | reading only; they work on one region at a time |
| Grouped | passes its parts on | as its parts | none of its own |

Users keep passing a GeoDataFrame and getting one. New is that a result can be passed directly to the next function. The map itself stays internal in 3.0.0.

### Compaction

Compaction in the plane already works on points and shared borders, in its own format. It spends much of its code finding the shared borders in polygons (snapping, T-junctions). This is the same
idea as the map, so the two are joined:

- **Input:** the borders come from the map. Repair of neighbors that touch without sharing points stays, as an explicit step of compaction, because only compaction needs it.
- **Inside:** compaction spaces points evenly along each border and changes who borders whom. That stays.
- **Output:** a new map with new borders. Blending from input to compacted map is not possible, as today; the nearest state is shown.
- **On the globe:** landmasses come from the borders. Copies shifted by 360 degrees, the grid of 1 m and the merging of polygons at the end are removed. Each landmass is still *calculated* in an
  equal-area view centered on it, and the positions are put back on the globe.

**Issue 424 asks for more: no flat view per landmass.** I recommend keeping the view as a calculation step. Measured on Africa, Europe and Asia, moving the center of the view by 20 degrees changes region centers by
8 km (median) and 220 km (largest). Moving it by only 0.01 degree changes them by the same: 8 km and 174 km. So the outcome depends on tiny differences in any case, and the flat view adds nothing measurable. Calculating directly on the globe would mean
rewriting the distance tests, border changes and island placement, about 1,000 lines (estimate).

Limits that remain: a landmass over half the earth is refused, and landmasses are compacted one by one, so two of them can overlap across a strait. Today the lost area is reported; the plan keeps that, and the crossing test of the map finds the place.

## Order of work

```
1 map, read, view
   |
2 flow in the plane
   |
3 flow on the globe
   |
4 results, animation, files
   |
   +--------------+----------------+
5 Voronoi     6 symbols, tiles   7 compaction      (at the same time)
   +--------------+----------------+
   |
8 remove the rest, documentation
```

Each step leaves the library working and removes the code it replaces. Line counts are estimates without tests.

### Steps

| | Changes | Removes | Lines |
|---|---|---|---|
| **1. Map** | New internal package: map, plane, sphere, read, view. Bug 426 is fixed where it is, in the ring areas | nothing | 900 new |
| **2. Flow, plane** | The loop, landmarks, coordinates, scaling of landmasses, ladders of grids and both repair modes work on the map | the packed coordinates in the loop; finding coast edges by comparing coordinates | 1,000 touched |
| **3. Flow, globe** | The same loop with the globe's grid and solver. Shortest-path edges. `validity="repair-crossings"` | the ring reading inside `to_plane`, which then uses the new reading (decided 2026-12-24); `sphere_rings.py` (691 lines, with the code of 416), most of `sphere_landmarks.py`, the globe copies in `sphere_prescale.py` and `sphere_component_flow.py` | 700 new, 1,200 removed |
| **4. Results** | Results, history, workflow, animation and save hold the map | matching of components and vertices between states; the flat-plane handling in `view.py` and `animation.py` | 800 touched, 400 removed |
| **5. Voronoi** | Takes a map or result; returns a map | conversion after a pre-morph | 200 |
| **6. Symbols, tiles** | Take a map or result, also for the pre-morph of tiles | conversion to and from the flat plane | 300 |
| **7. Compaction** | Takes and returns a map | second border finding, most of `compaction/sphere.py` | 500 |
| **8. Rest** | Documentation of edges, chaining and points; migration guide entries | `geo_utils/plane.py`, leftovers | mostly removal |

### Acceptance

| | Tests and acceptance | Results change? | Figures |
|---|---|---|---|
| **1** | Read, view, read again gives the same map: world, states, counties, turned worlds, a point on a pole. The polygon of 426 has its own area | no, except 426 | the 426 polygon |
| **2** | Density and cell owners equal today's to rounding. Same steps and errors for states and counties, for every option of the flow | rounding only | overlay of old and new outlines |
| **3** | The pole tests, the tests of 416, long runs without the stall rule, the turned worlds. Triangle around the pole at 60° N has the right area. Repair leaves no crossings on the world. No option lost | **yes**: a little everywhere on the globe, more for long edges. Also longitude and latitude input computed in a projection, when its edges are long | world before and after with input; triangle; crossings before and after |
| **4** | All states have the same points, also when a region starts or stops circling a pole. Save, load, continue equals continuing without saving, bit for bit. The case of 410 runs | exported polygons on the globe have fewer points | animation frames at longitude 180 and at the pole |
| **5, 6** | Same results from a GeoDataFrame as before. Passing a flow result equals passing its polygons, within a stated tolerance | rounding only, unless the input has long edges | one chain of each |
| **7** | In the plane, the same starting points and borders for the calculation. On the globe, areas as wanted, borders shared, no crossing within a landmass | **yes** on the globe, and possibly in the plane: compaction reacts to tiny differences (see above) | world and states before and after with input |
| **8** | No import of the old modules. The full test suite, all notebooks | no | none |

Every step also reports run time and memory. The prototype took about half of today's time for small maps, and 15 to 25 % less for counties.

### How the issues map to the steps

| Issue | Steps | Remark |
|---|---|---|
| 420 one state | 1, 2, 3 | comes first, the others build on it |
| 421 shortest paths | 1, 3 | together with 3, so results on the globe change once, not twice |
| 422 repair on the globe | 3 | the repair code exists once |
| 419 results and files, 410 | 4 | after the flow, so the file format is written once |
| 423 other types | 5, 6 | |
| 424 compaction | 7 | |
| 426 tiny part | 1 | no separate fix needed |
| 406 both poles | 3 | |

**The issue split alone would lead to a patchwork.** It has 419 first on top of today's rings. That state, its file format and its tests would be replaced by 420. The earlier study suggested
this order because only part of the work was planned for 3.0.0. The issues can stay as they are, as lists of what to accept; the pull requests follow the steps.

## Checks before writing library code

### Done for this plan (measured)

| Question | Result |
|---|---|
| Can the grid be filled from borders with exactly today's numbers? | Yes. Largest difference relative to the highest density: states 2·10⁻¹⁴, world on the globe 2·10⁻¹³. The region that owns each cell is the same in all cells |
| Also when input regions overlap? | Yes, 3·10⁻¹⁵, no owner differs. The earlier prototype got this wrong; the rule is now known |
| Is the information for landmass scaling there? | Yes. World: 125 landmasses against 124 today (the test code counts one hole as its own), the same coast length (357,294 km), found about 10 times faster |
| Do runs that stop with the "both poles" error finish? | Yes. World GDP without the stall rule still stops on current main, on grids 64 and 128, after 416. The prototype completes 5,000 steps. So did the four-block case of 416, and 24 runs with random weights finished normally |
| Does compaction accept borders from the map, without the 1 m grid? | Yes. Africa, Europe and Asia (123 regions): valid, areas within 10⁻⁷, 4 to 7 s |
| Is a tiny part read with its own area? | Yes, for three-point rings of 0.1 m², in both directions, and for one collapsed to a line |

**What following the area must handle.** In the 5,000-step world run, the areas of outlines that had folded ran up to three whole globes, of negative size. The largest change in one step was 0.37 of a globe; above 0.5 the method would pick
the wrong side. This happened only long after the best state, which is the one returned. Step 3 needs a test for it, and a rule: a region that has folded has density 0, as today.

### Still to do

Each takes a prototype, no library change. If one fails, the step named waits, and the design is reviewed.

| Check | Before step | Go if | If not |
|---|---|---|---|
| Landmass scaling `"flow"`, full run on the map | 2 | same errors as today on states and world | keep its polygons as input for that part only until understood |
| Repair with quadtrees, plane | 2 | same crossings and areas | convert at its boundary; decide whether to keep the mode |
| Ladder of grids and refinement | 2 | the same points through all grids | review rule 3 |
| Landmark polygons and lines, across 180 and at a pole | 3 | same shape as today, all states same points | marked points on landmark edges too |
| Same points through a workflow of several steps with repair | 4 | blending works between any two states | nearest state where counts differ |
| View of many animation frames | 4 | not slower than today | cache the cuts |
| Compaction with borders from the map, in the plane | 7 | the same starting points and borders for the US states | keep its own border finding, note it as an exception |

## Pull request 416 and D-34

416 is on main. It lets a folded outline be closed along the other pole. The new flow does not close outlines, so:

| Part of 416 | What happens |
|---|---|
| Choice of the closing pole in `sphere_rings.py` | removed in step 3 with the whole file |
| Tests: a folded outline and a folded hole keep their area | kept, rewritten for the map; same numbers |
| Test: four blocks near the pole do not end the run | kept unchanged |
| Changelog entry | kept |

**D-34** asks whether a run should end with a warning when an outline cannot be closed. After step 3 there is nothing to close and no such error. Recommendation: answer "replaced by the map
model", and do not build the warning into code that is about to be removed. If step 3 is dropped from 3.0.0, build it. Until step 3 is merged, the error can still occur.

## The number of points

| | Input to result | Blending between states |
|---|---|---|
| Flow | all input points, plus marked points | works |
| Flow with crossings repaired | more marked points, in all states | works |
| Quadtree repair | as today: its mesh changes the points | as today |
| Compaction, Voronoi | new points | nearest state, or a cut |
| Exported polygons | as the state, plus cuts at 180 and the poles | use the states, not the exports |

Today the world on the globe grows from 13,160 points to 42,239 on export, and the next step starts from those. This ends. The price is measured under "Exports without extra points".

### Points added on reading

An edge in a file means a line in the coordinates of that file. When the map is computed in other coordinates, points along the edge carry its shape over. The library does this today, every 25 km, with one
exception: longitude and latitude computed on the globe. The plan keeps this and marks the points.

| Input | Computed | What an edge means | Points added | Compared with today |
|---|---|---|---|---|
| equal-area projection | as given | straight line | none | the same |
| longitude and latitude | on the globe | shortest path | on edges over 1 degree | today none. The bundled world and US states have no such edge |
| longitude and latitude | in a projection, as `projection="auto"` does for a country or continent | shortest path | **every 25 km** | the same spacing. Today the points lie on the straight line of the projection |
| another projection | on the globe, or in a projection | straight line in the file's projection | every 25 km | the same for the globe. In a projection, today's points lie on the straight line of the new projection |

**So for Africa, the count still goes from 2,756 to about 8,400, and the result keeps the added points.** All states of the run have them, so blending works between any two states, including the input state of the run. Blending
from the user's own table does not work, as today. The added points cannot be dropped from the result: the flow has moved them off the straight line.

**Why not fewer points here?** They do more than carry the shape. They let long edges bend in the flow. Runs in the projection chosen by `"auto"`, default options, by GDP:

| Data | Points added | Coordinates | Average / largest error | Crossings | Invalid regions |
|---|---|---|---|---|---|
| Africa | none | 2,756 | 2.8 / 9.5 % | 7 | 2 |
| | over 1 degree | 2,756 | 2.8 / 9.5 % | 7 | 2 |
| | every 50 km | 4,895 | 2.8 / 9.3 % | 0 | 0 |
| | every 25 km | 8,435 | 2.8 / 9.2 % | **0** | **0** |
| Africa, simplified to 1 degree | none | 591 | 1.5 / 8.2 % | 11 | 6 |
| | over 1 degree | 1,769 | 3.0 / 9.0 % | 10 | 4 |
| | every 25 km | 6,782 | 0.3 / 8.7 % | 2 | 1 |

Repair without added points also removes all crossings, but on the simplified outlines the largest error rose to 50 %. Results for Africa by population with and without the added points differ by 0.9 % of a region's area (median) and 23 %
(largest). So dropping the points would change results.

**What changes for shapes:** the points move from the straight line of the projection to the shortest path. Outlines of the input change by at most 0.09 % of a region's area for Africa and 0.06 % for South America. With Africa simplified to 3 degrees, one
region changes by 10 %. This comes with step 3, together with the other changes of edges.

**The globe could also use 25 km.** Measured on the world without repair: 27,142 points instead of 10,355, 1.7 to 2.3 times the run time, and fewer regions whose outline crosses itself (by GDP on grid 256: 4 instead of 13). It does not remove
the crossings; repair does, with about 230 points. I recommend 1 degree there.

### Exports without extra points

An edge on the globe is the shortest path. In an exported table it is a straight line in longitude and latitude. The two differ for edges that the flow has stretched. Measured on hard cases, with crossings repaired, so the
computed map has none. The difference is given as a share of the region's computed area. "Every 25 km, as today" means today's spacing on the prototype's map, not the library's own export.

| Case | Points per export | Area difference, median / largest | Regions over 1 % | Shape difference, largest without Antarctica | Crossings in the export |
|---|---|---|---|---|---|
| **World GDP, grid 256** | | | | | |
| no extra points | 10,585 | 0.008 / 2.3 % (Denmark) | 2 | 3.7 % | 19 |
| where a line is off by over 1 km | 10,760 | 0.007 / 0.8 % | 0 | 3.7 % | 19 |
| every 25 km, as today | 28,902 | 0.000 / 0.03 % | 0 | 0.4 % | 11 |
| **World GDP, grid 512** | | | | | |
| no extra points | 10,668 | 0.009 / 1.3 % (Antarctica) | 2 | 2.7 % | 19 |
| where a line is off by over 1 km | 10,823 | 0.008 / 0.5 % | 0 | 2.7 % | 19 |
| every 25 km, as today | 28,962 | 0.000 / 0.15 % | 0 | 0.5 % | 6 |
| **World simplified to 3 degrees, GDP, grid 256** | | | | | |
| no extra points | 4,475 | 0.020 / 13 % (Denmark) | 10 | 17 % | 25 |
| where a line is off by over 1 km | 4,866 | 0.013 / 1.1 % | 1 | 7.8 % | 19 |
| every 25 km, as today | 21,046 | 0.000 / 0.2 % | 0 | 0.5 % | 7 |

- **How far lines are off:** at grid 256 the longest edge is 944 km, and 128 of 10,747 edges are off by more than 1 km. The largest distance is 27 km; with simplified outlines it is 84 km.
- **Antarctica** shrinks to a thin sliver of about 5,000 km² around the pole. Its shape differs by 12 to 17 %, and by 53 % with simplified outlines. With points every 25 km it still differs by 3 to 4 %.
- **Invalid polygons: yes, in two regions.** Antarctica and Greenland, both shrunk to about 5,000 km², cross themselves in the export of the world but not in the map. Points every 25 km do not prevent this: the same two regions
  are invalid. With simplified outlines it is Antarctica alone; with 25 km, also Eswatini, shrunk to nearly nothing.
- **Overlaps: no.** Neighbors share their points, so a border moves for both. The overlap was below 1 km² for the world and 4 km² for the simplified one.
- **Other data:** the world by population, grid 512, is off by at most 0.3 % in area outside Antarctica (3.2 % there).

**Recommendation:** no extra points by default. Offer an option that adds them where a line is off by more than a given distance, chosen once for all states of a result, so that their counts stay equal. Warn when an exported region differs by more
than 1 % in area, and name the option. The existing `repair=True` makes the invalid polygons valid. Errors reported by the cartogram refer to the computed map. Plots and animations of the library are drawn from the map, with curved edges.

**Saved files.** Today a file holds the polygons of the input and of the result. For the US states the input alone is 1.4 MB. A state on the globe has three numbers per point: 1.5 MB as text, or an estimated 0.8 MB as encoded
binary numbers inside the JSON file. The borders add 0.2 MB, once. So the numbers should be encoded to meet "no larger than today". Encoded numbers are also exact.

## Risks

| Risk | What limits it |
|---|---|
| Step 2 touches every option of the flow at once | results must equal today's to rounding, so any error shows |
| Something works in the plane and is forgotten on the globe | one list of options, tested on both |
| Input where neighbors do not share points exactly | treated as separate borders, as today; compaction joins them itself |
| Results on the globe change in step 3 | once, with figures, before the benchmarks are run |
| Old and new code side by side for a while | steps 2 to 7 each delete their part; step 8 checks that nothing imports it |
| Private modules used by others | the public helpers `unpack_geometries` and `reconstruct_geometries` stay |
| The release waits longer | steps 5 to 7 in parallel; the gridless flow (425) is not part of this |

## Effect on the 3.0.0 plan

- **Position:** with the feature work, before the web tool, the audits and the benchmarks. All of them would otherwise be done twice.
- **Issue 401** (turning globe) should wait for step 4. **Issue 311** (tiles) can go on; step 6 should come after its open pull requests.
- **Audits:** the code audit gets smaller, since the separate plane and globe code of the flow is a main subject of it. The test audit should follow step 8.
- **Migration guide:** what an edge on the globe means, fewer points in exports, passing results to the next function. JSON files of 2.x still load.

## Carried over to step 4

Left open by pull request 435 (step 3):

- states of one run on the sphere still have different vertex counts (issues 410 and 419);
- on repaired sphere runs, `lift_geometries`, `lift_coordinates` and `align_vertices` raise `ValueError` for states that
  close around a pole differently;
- projected input is converted to longitude and latitude before it is read, so its 25 km points are not marked as added.

## Carried over to step 8

- `coast_share`, used by `coast_floor` of `compact_coverage`, measures on the polygons. Measure it on the joined borders, with a before/after figure: results change for input whose neighbors overlap slightly.
- From issue 423: hand a result to Voronoi, symbol, tile and compaction calls without converting to polygons and back, with one shared helper. A result with crossing outlines is rejected today.
- From issue 424: keep the map in plane compaction results.
- Read sphere flow input once (`to_plane`, then `SphereRegions.from_plane`, today).
- Voronoi results keep a map of their cells, as the table of cartogram types says (D-63, decided 2026-12-25).

## Decisions for the owner

| | Question | Recommendation |
|---|---|---|
| 1 | Follow the eight steps instead of the issue order? | Yes. **Decided 2026-12-24: yes; the final state must not be a patchwork.** |
| 2 | D-34 | Answer "replaced by the map model"; build the warning only if step 3 is dropped. **Decided 2026-12-24: yes, build the warning now.** |
| 3 | Compaction on the globe: keep an equal-area view per landmass as a calculation step? | Yes, and change the text of issue 424. Alternative: calculate on the globe, about 1,000 lines more. **Decided 2026-12-24: yes.** |
| 4 | Keep the map internal in 3.0.0, and only allow passing results on? | Yes. It can be made public later, but not taken back. **Decided 2026-12-24: yes.** |
| 5 | Points added on reading: on the globe on edges longer than 1 degree; for longitude and latitude input computed in a projection every 25 km, as today, now marked and on the shortest path? | Yes to both. Alternative: 25 km everywhere, about twice the run time on the globe. **Decided 2026-12-24: yes.** |
| 6 | Exports without extra points for drawing? | Yes, with an option to add them where a line is off by a given distance, and a warning when a region's area differs by more than 1 %. **Decided 2026-12-24: yes, with the option and the warning.** |
| 7 | Saved workflows (pickle) from 2.x | Do not support; JSON results still load. **Decided 2026-12-24: not supported; record in the changelog with the change.** |

## Limits of this study

The checks use a prototype. Landmass scaling was checked on its inputs, not in a full run. Line counts, the file size with encoded numbers and the size of a globe compaction are estimates. Compaction was compared between views of one landmass, not against
the library's own output.

## Reproduce

Scripts are in `scripts/`. They need the helper scripts of [the grid study](../sphere-map-model-grid/), carto-flow and its bundled data. `cells_from_borders.py`: grid and owners. `folded_regions.py`, `folded_against_library.py` and `area_following.py`: pole
runs. `coast_edges.py`, `landmasses.py`: landmass scaling. `landmass_views.py`, `compaction_centers.py`: compaction. `points_on_reading.py`, `point_spacing.py` and `export_points.py`: added points and exports (they use the `view.py` here). `tiny_parts.py`: 426.
