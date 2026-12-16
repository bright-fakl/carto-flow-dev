---
title: "Proposal: nested group cartograms"
description: One cartogram type for the groups and another for the members of each group. All combinations of four types tested, with where overlap removal is needed.
kind: proposal
topic: nested cartograms
project: carto-flow
date: 2026-12-15
inputs: Counties of seven western US states, grouped by state, sized by population.
---

For [issue 209](https://github.com/bright-fakl/carto-flow/issues/209).

## The feature

Two independent choices: the type of cartogram for the **groups** (states, sized by their total) and the type for the **members** of each group (counties, inside their state).

## Which combinations work

Four types at each level, made with the functions on `main`. All 14 combinations that apply ran, in under 30 seconds together. Dashed lines are the state shapes from the first level.

![Grid of nested cartograms: rows are the type of the state cartogram, columns the type of the county cartogram](combinations.png)

The result depends on how the member type uses the state shape:

| member type | how it uses the state shape | works with | stays inside? |
|---|---|---|---|
| Voronoi | fills it | every group type | yes |
| Treemap | fills it | every group type | yes |
| Circles | uses only its position and size | every group type | no, about 20 % of the area is outside |
| Flow | deforms members that already fill it, without holding the outline fixed | group types that keep the state shape: flow, non-contiguous | no, about 20 % of the area is outside |

County area error within a state is below 1 % in all 14.

## Do they all make sense?

Judgment, for discussion.

| groups \ members | Flow | Voronoi | Treemap | Circles |
|---|---|---|---|---|
| **Flow** | weak: close to one flow cartogram of all counties | good | good | usable after overlap removal |
| **Non-contiguous** | weak: loses the state shape, which is the reason to choose non-contiguous | good | good | weak: the state shape is no longer visible |
| **Voronoi** | does not apply | good | good | weak: neither level shows geography well |
| **Circles** | does not apply | good | good | weak: the state circles add nothing over packing the counties |

## Is explode needed?

Overlaps between states have two sources:

1. **The group type overlaps by itself.** Non-contiguous states that grow run into their neighbors, whatever is drawn inside them.
2. **The member type spills out of the state shape.** Circles and flow.

Without either (flow, Voronoi or circles for the states, with Voronoi or treemap for the counties) nothing overlaps, and exploding is a choice of style.

## Is another overlap removal needed?

No. `carto_flow.geo_utils.explode_geodataframe` with `group_by` moves each state as a rigid body until a given gap is reached. With a small gap it is overlap removal, with a large gap an exploded view. Unmodified, it removed all overlapping pairs in the three cases below, in about 0.1 s each.

![Three nested cartograms with overlapping states, as computed, after explode with a small gap, and after explode with a large gap](separation.png)

One limit: the gap applies to all pairs of groups. It cannot separate only the overlapping states and leave the other neighbors touching.

## Proposed interface

The first level is any existing cartogram, unchanged. One new function does the second level, and explode stays a separate step.

```python
states = counties.dissolve("State Name", aggfunc={"Population": "sum"})
outer = create_flow_cartogram(states, "Population")            # any type

nested = create_nested_cartogram(
    outer, counties, "Population", group_by="State Name",
    members="treemap",                                         # or "voronoi", "circles"
)

nested = explode_geodataframe(nested, distance=50_000, group_by="State Name")  # optional
```

## Effort

| step | content | size |
|---|---|---|
| 1 | `create_nested_cartogram` with Voronoi, treemap and circles for the members; a warning that names `explode_geodataframe` when groups overlap; tests; how-to page with the grid above | one medium PR. Most of it is matching groups to shapes and placing members inside a shape that is not their own |
| 2 | Flow for the members | needs a flow that holds the outline fixed, to be useful. A study first |
| 3 | Tiles for the members | needs one tile size shared by all groups and a layout limited to a given shape. Not tested |

Step 1 is proposed for 3.0.0.

## Not tested

Tiles at either level, dot density, a different size variable per level, maps on the sphere, animation, and more than 7 groups.
