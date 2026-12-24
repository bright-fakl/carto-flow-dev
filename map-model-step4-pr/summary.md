---
title: "Map model, step 4: results, animation and files hold the map"
description: States hold the rings once and the positions of the points; sphere animations blend states; exports add no points by default
kind: pr
pr: 437
url: https://github.com/bright-fakl/carto-flow/pull/437
topic: flow
project: carto-flow
branch: feat/map-model-results
base: feat/map-model-flow-globe
date: 2026-12-24
related: map-model-plan, map-model-step3-pr
before: sphere results are polygons, read again by the next step and by animations
after: results keep points and borders; polygons are built when asked for
inputs: bundled world countries and US states
---

## Short answer

- Results, history, workflow, animation and save hold the map. Depends on the step 3 pull request.
- `animate_workflow` on the sphere works (issue 410), and animations of separate sphere runs move each point to
  itself (issue 432). Save, load, continue gives exactly the same points as continuing without saving.
- Sphere exports have the points of the computation: 14,220 instead of 47,718 for the world countries.
  `line_tolerance=` adds points; a warning names regions whose exported area differs by more than 1 %.
- Two costs against the base: sphere workflow pickles are 14 % larger, and the sphere history animation takes 20 to
  30 % longer per frame.

## Results

Two morphs of a sphere workflow, `to_geodataframe` drawn in Equal Earth, input outline in gray. The first morph is
the same as on the base. The second continues from the state instead of from polygons read again; its errors agree to
two digits, and points differ by 0.1 km in the median, 150 km at the 99th percentile and 1,800 km at most. Plane
results differ from the base by rounding only.

![States](states.png)

## Between two runs

Halfway between two sphere cartograms of one input. On the base, the exported tables have different numbers of
vertices, and the animation pairs them by index.

![Between](between.png)

## Cost

Two morphs (300 and 100 iterations at most, a snapshot every 10), 2 threads, one measurement per case.

| | sphere base | sphere | EPSG:8857 base | EPSG:8857 | US states base | US states |
|---|---|---|---|---|---|---|
| Run (s) | 0.91 | 0.81 | 0.26 | 0.25 | 0.30 | 0.31 |
| Export (ms) | 189 | 154 | 0.7 | 1.0 | 0.8 | 1.2 |
| JSON file (MB) | 2.67 | 2.00 | 2.74 | 1.94 | 6.51 | 4.47 |
| Load JSON (ms) | 43 | 25 | 42 | 25 | 102 | 56 |
| Pickle (MB) | 10.7 | 12.2 | 11.5 | 9.3 | 9.2 | 8.3 |
| Peak memory (MB) | 419 | 428 | 396 | 388 | 413 | 419 |
| Workflow animation (ms per frame) | raises | 32 | 4.2 | 4.2 | 7.5 | 6.2 |
| History animation (ms per frame) | 99 | 121 to 131 | 57 | 58 | 100 | 105 |
| Nearest animation (ms per frame) | 27 | 31 | 3.6 | 3.8 | 4.9 | 5.4 |

The sphere pickle grows because a state holds three coordinates per point, and the polygons it replaces held two.
The sphere history animation builds curved edges for every snapshot.

## Exports

With the points of the computation only, 1 or 2 of 176 regions of the test runs differ from their computed area by
more than 1 %. The largest case is Western Sahara (7 %, 4,200 km² computed), whose computed outline crosses itself:
`line_tolerance=` does not change it, and the warning says so.

## For review

- Animations raise for GeoDataFrame keyframes with different vertices; before, rings were resampled by index when
  there were no colors.
- On the sphere, the polygons of `align_vertices` can differ in count for a region that goes around a pole in one
  result only. Passing the cartograms to the animation has no such limit.
- Projected input read on the sphere still gets its added points along straight lines of the projection, not along the
  shortest path. Only the input state of a workflow marks the added points.
- The plane handling of the view functions stays; other cartograms use it.
- Animations of landmarks and displacement coordinates (issue 431) and of outline styles (issue 434) are unchanged.

## Checked

Flow, sphere, symbol, Voronoi, globe, plot and save tests: 2,256 passed before the last small change (sharing the
start state), flow and save tests again after it. mypy and pre-commit pass.
