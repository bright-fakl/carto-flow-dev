---
title: "Proposal: nested group cartograms"
description: States sized and separated, with a cartogram of districts inside each. Interface, effort and a prototype.
kind: proposal
topic: nested cartograms
project: carto-flow
date: 2026-12-15
inputs: 432 congressional districts of the contiguous US, grouped by state, sized by population.
---

For [issue 209](https://github.com/bright-fakl/carto-flow/issues/209).

## Prototype

![Input map of congressional districts, and three nested cartograms: flow, Voronoi and tiles, each with the states separated](nested.png)

Made with the functions on `main` and about 15 lines that shrink every state toward its own center by the same factor (0.84). The whole script runs in about 13 seconds.

| variant | how it was made | district area error, before separation |
|---|---|---|
| flow | one flow cartogram of all 432 districts; the states follow as unions of their districts | median 0.9 %, 95th percentile 4.9 %, max 10 % |
| Voronoi | weighted Voronoi cells of the districts inside each state outline of the flow result | median 6.5 %, 95th percentile 20.5 %, max 49 %, at untuned settings |
| tiles | the `tiles` layout on the flow result, one tile per district | one tile per district |

## What this shows

- **No new cartogram algorithm is needed.** A flow cartogram of the members already sizes each group by its total, so level 1 and level 2 come out of one run.
- **The new piece is separating the groups.** Shrinking all groups by the same factor keeps the areas proportional across groups, and works on the output of any cartogram type. It does not guarantee a gap: 6 pairs of states still overlap by more than 1 % of the smaller state. A real implementation has to push those apart.
- **Members inside an outline is a loop over groups.** The Voronoi variant calls `create_voronoi_cartogram` once per state.

## Proposed interface

Two composable pieces instead of one function with nested options.

```python
# 1. Separate the groups of any result
flow = create_flow_cartogram(districts, "Population")
nested = separate_groups(flow.to_geodataframe(), by="State Name", gap=30_000)

# 2. Voronoi cells inside the outline of each group
cells = create_voronoi_cartogram(flow.to_geodataframe(), weights="Population", within="State Name")
nested = separate_groups(cells.to_geodataframe(), by="State Name", gap=30_000)
```

- `separate_groups(gdf, by, gap)` returns the same rows with new geometries. `gap` is the minimum distance between two groups, in the units of the coordinates.
- `within=` on `create_voronoi_cartogram` computes each group separately, clipped to the group's outline. It is different from the existing `group_by`, which keeps groups contiguous inside one common outline.
- Tiles need no new argument in the first version: run the layout, then `separate_groups`.

## Effort

| step | content | size | in 3.0.0? |
|---|---|---|---|
| 1 | `separate_groups`: shrink, resolve remaining overlaps to the requested gap, tests, a how-to page with the three variants | one PR, small to medium. The overlap resolution is the only uncertain part | recommended |
| 2 | `within=` for Voronoi: per-group runs, one result object with errors and status over all groups, area accuracy at default settings | one PR, medium | optional |
| 3 | `group_by` for tiles that guarantees each group's tiles are connected with one tile per member | unknown until looked at; the prototype does not enforce it | later |
| 4 | Another method at level 1 (proportional, one symbol per group), where members have to be mapped into a footprint that was not derived from them | large, needs a study | later |

## Answers to the open questions in the issue

- **Footprint of a group at level 2:** the level 1 outline.
- **How the gap is chosen:** the user gives it as a distance. Groups stay close to their positions; they shrink in place and move only as far as needed to clear their neighbors.
- **One function or composition:** composition, as above.
- **A different size variable at level 2:** possible with step 2 (the flow by one column, the Voronoi weights by another). Not possible in the flow-only variant.

## Not covered

Animation between the nested and the joined map, landmarks, and maps on the sphere.
