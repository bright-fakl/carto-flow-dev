---
title: "Compaction: following vertices from input to result"
description: Design study for issue 540. Matching the input outlines to the result outlines gives two states with equal vertex counts that can be interpolated linearly, without changing the engine.
kind: proposal
status: open
topic: flow, infra
project: carto-flow
date: 2027-01-02
---
Study for [issue 540](https://github.com/bright-fakl/carto-flow/issues/540). Prototype only, on `main` at ea48380; no
library change.

## Recommendation

Compute the matching after the run, from the finished result. The compaction engine already records, for each point of
its final mesh, where that point started. From this, every output ring is matched to its input ring:

1. Each result vertex gets a place on the input ring: the nearest point to where it started. Where two regions share a
   border in the input, both use that border, so they get the same places.
2. Points where three or more regions (or regions and water) meet are tied to the same meeting point of the input.
3. Places are made to run in order around the ring.
4. Every input vertex is added to the ring at its place.

Both states then have the same rings with the same number of vertices: **all input vertices and all result vertices**.
The first state has exactly the input shape, the last exactly the result shape, and one linear interpolation joins them.
No options and no tuned values. The result of `compact_coverage` itself does not change.

It fits 3.0.0 for computations in the plane without `merge_parts`: one module of about 200 lines, a way to get the two
states from the result (for example `matched_geometries()` returning two GeoDataFrames), and tests. It reads only the
final mesh, so it does not depend on the number of continuation steps (checked with one and five).

## Designs compared

| design | vertices per state | first state | last state | verdict |
|---|---|---|---|---|
| A: move each input vertex like the nearest mesh point | input | exact | 0.3 to 6.9 % of the map area differs from the result; region areas off by up to 54 % | no |
| B: matched outlines, input vertices only | input | exact | 0.02 to 1.2 % differs; small regions off by up to 37 % | only if the input count must be kept |
| **C: matched outlines, input and result vertices** | input + result | exact | exact | recommended |
| D: carry the matching through every mesh change in the engine | input + result | exact | exact | not prototyped; see below |

D would change the mesh, surgery and merge code. It is the clean way to handle merged parts, but it does not remove the
openings at released borders.

![Last state of design C and design A, strong settings](baseline.png)

## Intermediate states

Columns: input, 25 %, 50 %, 75 %, result.

### Released borders

US states, flow cartogram of population, then compaction with `strength=1.0`, `release=0.2` (strong on purpose:
13 borders released, 12 new ones, 35 attempts at cutting thin arms). The second row shows the largest opening.

![Released borders](released.png)

### Islands

US states from census data (49 regions, about 33,000 input vertices, over 1,000 small islands), flow cartogram, then
compaction. Islands move as rigid shapes.

![Islands](islands.png)

### Area preservation

US states with Alaska, compaction with default settings.

![Area preservation](states.png)

## Gaps and overlaps in intermediate states

- A border that the input and the result share has the same vertices and the same motion on both sides, so no gap or
  overlap can open there.
- A **released border** opens a gap from the start, while the two regions that become neighbors only touch at the end.
  So there are openings during the animation, and none at either end. This follows from one straight interpolation with
  a change of neighbors.
- **Small folds**: on the census map, up to 17 of 49 regions are reported invalid in a middle state. Most differ by
  rounding only; the largest fold is 0.19 % of its region. The prototype does not repair them.
- **Areas** do not change linearly in between.

| run | openings at 50 % (share of map area) | overlap at 50 % | largest difference from a linear change of area |
|---|---|---|---|
| states, default | 0 | 0 | 0.9 % |
| states, `strength=0.9` | 0 | 0 | 3.7 % |
| states, flow then compaction | 0 | 0 | 1.3 % |
| same, `strength=1.0`, `release=0.2` | 0.8 % | 0.08 % | 10 % |
| census, flow then compaction | 0.001 % | 0 | 2.2 % |

## Run time and memory

One thread, on a machine that was also doing other timing runs. Memory is the peak traced by Python during the matching.

| map | compaction | matching | matching memory | vertices: input / result / per matched state |
|---|---|---|---|---|
| states | 5 to 15 s | 0.13 s | 4.5 MB | 5,177 / 6,472 / 11,486 |
| states, flow then compaction | 5 to 6 s | 0.12 s | 4 MB | 5,177 / 4,884 / 9,898 |
| census, flow then compaction | 19 s | 1.1 s | 23 MB | 32,262 / 11,150 / 36,879 |

The result object would have to keep the final mesh (under 1 MB on these maps) so that the matching can be made on
demand.

## The questions of the issue

**Which input state is matched?** Both: every input vertex is kept, and the result vertices are added. The input count
alone is not enough (design B), because the result's curves have more bends than the input has vertices in places.

**Changes of neighbors.** Released borders: the two sides get separate vertices that coincide at the start. Cut arms:
the input vertices of the arm end up on the edge that cuts it off. Merged parts (#539): **not solved.** Two input
rings become one output ring; the prototype starts 0.8 % of the map area away from the input on the census map with
`merge_parts=True`. A single pair of states would need either the joining neck in the first state or a change in the
number of rings. Proposal: do not offer matched states with `merge_parts` in 3.0.0.

**Detail that resampling drops.** Kept: input vertices are in the first state as they are. In the last state they lie on
the result outline, so they cannot move into crossing positions there.

**Islands, collapsing parts, regions with no area.** Rigid islands translate linearly. Parts that the compaction absorbs
or removes shrink to a point in the prototype. Regions with a target of zero and holes that close completely were not
tested; a closing hole would also shrink to a point.

**Sphere.** Not prototyped. The matching could be made in the local projection of each landmass. The added points at
longitude 180, at the poles and along long edges would then have to be made for each frame after interpolating, so a
fixed pair of GeoDataFrames would not be enough. Proposal: plane only in 3.0.0.

**Straight interpolation free of overlaps?** Not in general: see above. Proposal: accept the openings and small folds,
and say so in the documentation. Avoiding the openings needs a middle state at which the released border has become a
point, which is more than one interpolation.

**Record intermediate states of a run?** No. Continuation steps and rounds are steps of a solver, each with its own
mesh, and each pair of them would need the same matching.

**Earlier flow states (`Cartogram.lift_coordinates`).** The matching says, for each vertex, on which input segment it
lies and where. The same places can be evaluated on any state that has the vertices of the flow result, including lifted
earlier states. Tested for input, flow, compaction on the census map: interpolating from the original input straight to
the compacted result gives at most 15 regions with small folds and 0.0002 % overlap. On the US states in longitude and
latitude the flow run adds vertices before it starts, so the original has to be lifted first; not run.

## Not tested

The sphere, `allow_split`, `coast_floor`, `min_part_area`, point rows and landmarks, regions with a target of zero,
holes inside a region that close. The animation was judged from five still frames, not played. Timings are single runs.
