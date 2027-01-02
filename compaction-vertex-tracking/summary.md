---
title: "Compaction: following vertices from input to result"
description: Design study for issue 540. Borders present in input and result are matched, the others shrink to a point in one middle state, so each half of the animation is a linear interpolation without gaps. Works in the plane and on the sphere; merged and split parts are not finished.
kind: proposal
status: open
topic: flow, infra
project: carto-flow
date: 2027-01-02
---
Study for [issue 540](https://github.com/bright-fakl/carto-flow/issues/540). Prototype only, on `main` at ea48380; no
library change.

## Recommendation

Make the matching after the run, from the finished result, with **three states: input, a middle state, result**. The
compaction engine records where each point of its final mesh started, and that is all the matching needs.

1. Cut input and result outlines into **borders**: stretches between two points where three or more regions (or regions
   and water) meet, each labelled with what lies on its two sides.
2. A border of the result and a border of the input with the same two sides are **matched**. Along a matched border the
   vertices of both are kept, placed by where the result vertices started.
3. Every other border **shrinks to a point**: an input border that no longer exists, or a new border of the result.
4. The **middle state** is halfway between input and result on the matched borders, with each group of shrunk borders
   at one point.

The animation interpolates linearly from the input to the middle state, then from the middle state to the result. Both
states of a border are shared by its two sides, so no gap or overlap can open from neighbors moving differently. With no
change of neighbors, the middle state is exactly halfway and the whole is one linear interpolation. There are no
options and no tuned values. The result of `compact_coverage` itself does not change.

| case | state of the study |
|---|---|
| released borders, cut arms, removed and absorbed parts, islands | works in the prototype |
| sphere: longitude 180, pole, landmass by landmass | works in the prototype, same matching |
| merged parts (`merge_parts`) | **not finished** |
| split parts (`allow_split`) | **not tested**; expected to need the same work as merging |

It fits 3.0.0 for the plane and the sphere if matched states are not offered with `merge_parts` and `allow_split`: one
module of about 300 lines, a way to get the states from the result, and tests. It reads only the final mesh, so it does
not depend on the number of continuation steps.

### What a consumer does

Play two segments: for a position `t` up to 0.5 interpolate `input → middle` at `2t`, after that `middle → result` at
`2t - 1`. Each segment is a pair of states with equal rings and vertex counts. The two segments can differ in count
where neighbors change (9,169 and 9,195 vertices in the released-borders run below).

## Designs compared

| design | first and last state | gaps in between |
|---|---|---|
| move each input vertex like the nearest mesh point | last state differs by 0.3 to 6.9 % of the map area | openings at released borders |
| matched outlines, input vertices only, one interpolation | small regions off by up to 37 % in the last state | openings |
| matched outlines, input and result vertices, one interpolation | exact | openings, 0.8 % of the map area in a strong run |
| **matched borders, middle state** | exact | none in that run |
| record the matching through every mesh change in the engine | exact | not prototyped |

Keeping only the input vertex count does not work, because the result's curves have more bends than the input has
vertices in places.

![Last state with matched outlines and with nearest-point movement](baseline.png)

## Changes of topology

### Released borders

One interpolation opens gaps: the two released regions part from the start, while the two new neighbors only touch at
the end. With the middle state, the old border shrinks to a point and then the new one grows from it.

Four rectangles, one border exchanged:

![One exchange](topology_exchange.png)

US states, flow cartogram of population, then compaction with `strength=1.0`, `release=0.2` (strong on purpose: 13
borders released, 13 new). The largest opening of the single interpolation:

![Released borders](topology_released.png)

| | openings at 50 % | overlap at 50 % | largest difference from a linear change of area |
|---|---|---|---|
| one interpolation | 0.79 % | 0.08 % | 10 % |
| middle state | 0 | 0.001 % | 29 % |

The price is that areas change less evenly, most where borders shrink, and that the speed changes at the middle.

### Cut arms

The vertices of an arm slide onto the edge that cuts it off, or the arm's border shrinks to a point. The flow-then-compaction runs all cut
arms (6 to 149 attempts per run), with no separate handling.

### Removed and absorbed parts, closing holes, islands

Parts that are removed or absorbed shrink to a point over the first segment. With `min_part_area="300 km2"` on census
states (1,094 parts removed) both ends are exact. Islands move as rigid shapes. A narrow hole in a single region shrank
evenly, but did not close completely; a hole that closes completely was not tested.

### Merged parts: not finished

A merged outline is made of stretches of two input outlines. The prototype cuts the result outline where its vertices
started on a different input part. On census states with `merge_parts=True` (28 merges) this is not enough: one of 49
regions grows to five times its area in the middle (below), 3 regions are invalid in the first state, and openings of
0.8 % of the map area appear (the result itself has 0.6 % enclosed water).

![Merged parts, the failing region](topology_merge.png)

The cause is that one input coast can feed several result stretches. Finding those cut points afterwards would need a
threshold on how far the start positions jump. Proposal: let the engine record the end points of each merge (and
split) when it makes it. This is a small change in the engine, not prototyped.

### Splits: not tested

`allow_split` produced no split on US states or on a synthetic map with a thin neck.

## Sphere

The same matching is made for each landmass in the plane in which it was compacted. Its points are then put on the
sphere, each state is interpolated there (straight between unit vectors, then normalized), and the existing drawing
function of the map cuts every frame at longitude 180 and closes it at the poles. The plane differs only in that the
points are not normalized and nothing is cut.

Two things are specific to the sphere:

- Vertices added on an edge have to be placed along the great circle of the edge, not along the straight line of the
  projection.
- Cutting happens per frame, so the longitude and latitude polygons of the frames differ in vertex count (9,276 to
  9,314 below). The states with matching vertices are the points on the sphere. A fixed pair of GeoDataFrames in
  longitude and latitude cannot carry a crossing of longitude 180.

17 countries, including Russia, Antarctica, Fiji, Canada and the United States, `projection="sphere"`, `strength=1.0`,
`release=0.2`. Straight edges in the second row are the crop of the figure; the line to the pole in the first is the cut
of the polygon.

![Sphere](sphere.png)

The first and last states differ from input and result by 0.005 % and 0.02 % of the area, the latter in thin slivers
along coasts (cause not established). Overlap stays below 0.001 %. Landmasses are compacted one after another and only
their end positions are checked against each other. The matching took 0.3 s, the compaction 9 s, one frame 0.1 s.

## More intermediate states

Without changes of neighbors. Columns: input, 25 %, 50 %, 75 %, result.

US states from census data (49 regions, about 33,000 input vertices, over 1,000 small islands), flow cartogram, then
compaction:

![Islands](islands.png)

US states with Alaska, compaction with default settings:

![Area preservation](states.png)

**Small folds** remain in middle states: on the census map up to 16 of 49 regions are reported invalid. Most differ by
rounding only; the largest fold measured (with one interpolation) was 0.19 % of its region. Nothing repairs them.

## Run time and memory

One thread, on a machine that was also doing other timing runs. Memory is the peak traced by Python during the matching.

| map | compaction | matching | matching memory | vertices per state |
|---|---|---|---|---|
| US states | 5 to 15 s | 0.2 s | 4.5 MB | 11,752 |
| US states, flow then compaction, released borders | 12 s | 0.15 s | 3.7 MB | 9,169 / 9,195 |
| census states, flow then compaction | 19 s | 0.6 s | 8 MB | 37,209 |
| same, parts removed | not recorded | 0.5 s | 8 MB | 36,626 / 31,786 |

The result object would have to keep the final mesh of each landmass and its projection (about 1 MB on these maps).

## Other questions of the issue

**Detail that resampling drops.** Kept: input vertices are in the first state as they are. In the last state they lie on
the result outline, so they cannot cross there.

**Record intermediate states of a run?** No. Continuation steps and rounds are steps of a solver, each with its own
mesh, and each pair of them would need the same matching.

**Earlier flow states (`Cartogram.lift_coordinates`).** The matching places each vertex on a segment of the compaction
input. The same places can be evaluated on any state with the vertices of the flow result, including lifted earlier
states. Tested with one interpolation, from the original input over a flow cartogram to the compacted result, on the
census map: 0.0002 % overlap and at most 15 regions with small folds. On US states in longitude and latitude the flow
run adds vertices before it starts, so the original has to be lifted first; not run.

## Not tested

Split parts, `coast_floor`, point rows and landmarks, regions with a target of zero, holes that close completely. The
animation was judged from five still frames, not played. Timings are single runs.
