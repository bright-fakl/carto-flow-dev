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

## Design

A nested cartogram is a list of levels, each with a grouping and a cartogram type. There are three ways to compute it: in succession from the top down, from the bottom up, or in one step.

**In succession.** The first type is applied to the groups, then the second type inside each group's result. Whether a pair of types works follows from what the first passes on and what the second needs:

| second type needs | after flow or non-contiguous (member polygons are passed on) | after Voronoi, circles or tiles (only the group shape is passed on) |
|---|---|---|
| values only: treemap | works | works |
| values and a point per member: Voronoi, circles | works | fill in: fit the input points into the group shape |
| values and member polygons for placement only: tiles | works | fill in: fit the points, then use their Voronoi cells as polygons |
| values and member polygons whose shape is the result: flow, non-contiguous | possible | prohibited: filled-in polygons would have invented shapes |

A third or deeper level follows the same rule, with the previous level in the role of the groups.

**From the bottom up.** Each group's input outline is scaled to the area of its total value, the member type is run inside it, and the finished groups are then placed as rigid bodies, for example with `explode_geodataframe(..., group_by=...)`:

![Three bottom-up nested cartograms with flow, Voronoi and circle counties: input, counties computed per state, states moved apart](bottomup.png)

| counties | time for all states | median county area error |
|---|---|---|
| flow | 3.0 s | 0.9% |
| Voronoi | 1.7 s | 0.0% |
| circles | 2.0 s | 0.0% |

Moving the states apart took 0.1 s or less. No geometry has to be filled in, and no member type is prohibited: every group starts from input polygons, and nothing above the members constrains their shape. In return the group level is a placement (keep position and explode, pack, compact) and not a free choice of cartogram type, because a Voronoi, treemap or tile step on the groups would replace what the members produced.

**In one step.** Some types compute both levels in one run on the members: flow (the group is the union of its members), tiles with `group_by`, and Voronoi with `group_by`. The result has one row per member and the group column, so `explode_geodataframe(..., group_by=...)` separates the group level afterwards:

![Three one-step results on the counties, each next to the same result exploded by state: flow, Voronoi with group_by, grouped tilegram](onestep.png)

All three separate in under 0.2 s with the existing function. A group moves as one rigid body, including pieces of it that are detached (see the slivers of Oregon in the Voronoi row). The one-step Voronoi run took 196 s with topology repair.

## Where the counties get their geometry

A state cartogram returns one shape per state, with no counties in it. The county shapes are made new, inside that shape:

![Five steps for California: input counties, the Voronoi state shape, county points copied into the shape, Voronoi county cells, treemap county cells](geometry-source.png)

| member type | what it takes from the input counties |
|---|---|
| Voronoi | one point per county, copied into the state shape, and the population |
| Treemap | the population only |
| Circles | one point per county, for the arrangement, and the population |
| Tiles | the population, for the number of tiles, and a point per county, for which tiles |
| Flow | the county polygons themselves, which is why it needs a state type that keeps the state shape |

How the points are copied depends on the state type. Flow states carry them with the flow and non-contiguous states scale them with the state, both exact. Voronoi, circle and tile states have a new shape, so the points are fitted into it; the prototype uses a simple bounding box fit, which bunches them, and doing this well is part of the work.

## Filling in, per combination

Decided so far:

1. **Voronoi states, Voronoi counties:** the county centroids are passed as landmarks to the state-level Voronoi run, and their positions in the state's cell are the seeds of the county-level run.

2. **Voronoi states, circle counties:** the county centroids are passed as landmarks, as in 1, and the circles are packed from those points without a border constraint, at one scale for the whole map. Overlap between states is removed with `explode_geodataframe(..., group_by=...)`, so the total area stays as initially calculated.

3. **Voronoi states, tile counties:** the county centroids are passed as landmarks, as in 1. The tiles layout then runs separately in each state, on that state's points, with the state's cell as boundary and a tile size of cell area / number of tiles. Tiles are uniform within a state and can differ in size between states. Overlap between states is removed with explode. The tiles layout needs to accept points and a boundary; several tiles per point (`tile_count`) is optional. To be evaluated on the result.

General decisions:

- Each level has its own cartogram type and can have its own size variable.
- When both levels have the same type and a one-step version exists, the one-step version is the default. The user can choose to run the levels in succession.

Principle: a level may compute shared settings (such as one symbol scale) from its whole input. The layout within a group sees only that group. Styling runs once, on the combined result.

4. **Voronoi states, non-contiguous counties:** allowed. The county polygons are passed as landmarks to the state-level run and come out warped into their state's cell, a non-contiguous cartogram runs per state on the warped counties at one scale for the whole map, and explode is applied within each state and then to the states. Needs `landmarks` to accept polygons, and handling of islands.

County polygons sent through the landmark map into their state's Voronoi cell, then scaled by population, then exploded within the state (islands left out):

![Washington, California and Arizona: input counties, counties warped into the state's Voronoi cell, a non-contiguous cartogram of the warped counties, and the same after explode](warped-counties.png)

5. **Voronoi states, flow counties:** allowed. The county polygons are passed as landmarks, as in 4. A flow cartogram runs per state on the warped counties and is free to change the state's outline, and explode is applied to the states. A fixed-outline option for flow could be added later.

6. **Circle states, Voronoi counties:** allowed. The county centroids are passed as landmarks to the state-level run and are the seeds of a Voronoi run per state, with the state's circle as boundary. No explode needed. Needs `landmarks` in symbol cartograms ([#319](https://github.com/bright-fakl/carto-flow/issues/319)).

7. **Circle states, circle counties:** in succession by default (county centroids as landmarks, circles packed per state at one scale, explode). One-step is the default only if the one-step version keeps groups together; in grouped packing the grouping is only an attractive force.

   Explode separates intermingled groups, but the groups keep the holes that the other group left. It does not separate a group that surrounds another, because it pushes along the line between the two centroids:

   ![Three pairs of circle groups before and after explode: partly intermingled and fully intermingled groups are separated, a group surrounding another is not](explode-intermingled.png)

8. **Circle states, tile counties:** as in 3, with the state's circle as boundary. Best fit: the layout uses exactly as many tiles as needed, the ones that overlap the boundary most, and explode is applied to the states. This definition of the boundary also applies to 3. More available tiles stay possible through `compactness`.

9. **Circle states, non-contiguous counties:** as in 4, with the county polygons warped from the state's outline into its circle. Needs `landmarks` in symbol cartograms to accept polygons.

10. **Circle states, flow counties:** as in 5, with the county polygons warped into the state's circle. Flow is free to change the outline, so the states are not circles in the result.

11. **Tile states, Voronoi counties:** one tile per state. The county centroids are mapped from the state's outline into the state's symbol as drawn, which is the full tile if the state level has no size variable, and Voronoi runs per state with the symbol as boundary. No explode is needed while the symbols fit in their tiles; explode is still offered.

12. **Tile states, circle counties:** the county centroids are mapped into the state's symbol, and each state's circles are packed separately from its own points. Explode is offered. Default scale: one for the whole map, total area of the state symbols / total county value, with a warning when states overflow a lot (e.g. state symbols all the same size). Option: fit each state's circles to its own symbol, which makes counties not comparable between states.

13. **Tile states, tile counties:** the one-step grouped tilegram by default. Option: in succession, with one tile per state, the county centroids mapped into the state's symbol and the tiles layout run per state with the symbol as boundary (best fit as in 8).

14. **Tile states, non-contiguous counties:** as in 9, with the county polygons warped into the state's symbol. Default scale and per-state option as in 12. Explode within each state, and offered for the states.

15. **Tile states, flow counties:** as in 10, with the county polygons warped into the state's symbol. Default: flow keeps the symbol's area, with a warning when the state symbols are not sized by the county variable. Option: rescale the warped counties to one scale for the whole map first.

This completes the combinations for top-down nesting.

### Bottom-up

The county level runs on each input state as it is, at input size. The state level takes the output of the county level as its input and does all resizing of states.

Decided so far:

Bottom-up is supported only for a state level that keeps the county area guarantee by treating each state as a whole: non-contiguous states, which translate and uniformly scale each state. Explode is not a cartogram and so not a state level; it is an optional step to remove overlap between states.

1. **Flow states.** Top-down only (one step for flow counties with the same size variable). A flow keeps relative areas within a state only approximately; top-down, Voronoi or treemap counties run in the final flow outline and are exact.
2. **Voronoi states.** Top-down only. A Voronoi state keeps only the position and value of the incoming state, so finished counties would have to be warped into a cell of a different shape (which distorts county areas) or moved into it unchanged (which does not fit).
3. **Circle and tile states.** Top-down only, for the same reason: the state outline is replaced by a symbol.
4. **Non-contiguous states.** Supported with any county type. The county results are assembled into one row per state, with the county geometries as interior and optionally the input state boundary as outline. The state level computes one translation and scale per state:
   - same count, proxy count, equal states or equal counties: outline and interior are scaled together, with the area measured on the interior;
   - a different county count as symbol size: only the outline is scaled, with the area measured on the outline; the symbols are moved and keep their map-wide scale, with a warning if they do not fit.

### One step

Decided so far:

1. **Flow + flow.** Accepted as a thin path: the two levels are reduced to one target area per county (same count, proxy count, equal states or equal counties) and the existing flow runs once on the counties. No flow-specific code beyond that and no top-down flow + flow option; the docs show the recipe for calling the flow directly. The nested pipeline adds explode (and possibly compaction) of the states as a convenience, provided the API stays simple.
2. **Tiles + tiles.** Without a state size variable, the default is the existing grouped tilegram: one tile per county, a state's area is its number of counties, and symbols in the tiles can be sized by a county count. With a state size variable, the levels are computed in succession (top-down decision 13). `tile_count` together with `group_by` is not part of this feature. Explode is available on the result; compaction does not apply to tiles.
3. **Voronoi + Voronoi.** Succession is the default (top-down decision 1), because it guarantees that each state is in one piece. One step is available as an option: a thin path to the existing `group_by` and contiguity repair, with a warning naming any states that are still split. Explode and compaction of the states are available on the result.
4. **Circles + circles.** Succession is the default (top-down decision 7). One step is available as an option: a thin path to the existing `group_by` and `group_weight`, with a warning naming states that end up intermingled. A state size variable with this option is an error.

A level's area guarantee survives the next level only if that level treats each state uniformly. Bottom-up, a state level that warps the counties changes their relative areas; top-down, non-contiguous and circle counties replace the state's area by the sum of their symbols.

### Size variables per level

Size variables are counts that add up from counties to states; ratios go into color. The supported combinations:

1. Same count at both levels (default).
2. A state count split over the counties by a proxy count, declared as such (for example state GDP split by county employment).
3. Equal-sized states, with county shares within each state.
4. A state count as area and a different county count as symbol size, with symbols at one map-wide scale.
5. A state count as area and equal counties, showing the number of counties.

Two different variables for space-filling counties are not supported otherwise: the counties would be drawn in area handed out by the state variable, so county areas are not comparable across states. A state cartogram with counties only carried along is a single-level cartogram and not part of this feature.


## API

Decided so far:

1. **Shape of the call.** A list of steps in execution order. A `Level` has a cartogram type, optionally the options of that type, and for the state level the column that defines the states. Exactly two levels are supported for now. There is no direction argument: top-down lists the state level first, bottom-up (non-contiguous states) lists the county level first. `one_step=None` uses the default for the pair, `True` asks for one step and raises if the pair has none, `False` asks for succession.

   ```python
   create_nested_cartogram(
       counties,
       steps=[
           Compact(0.2),
           Level("voronoi", by="state", size="population"),
           Compact(0.3),
           Explode(gap=50_000),
           Level("flow", size="population"),
           Explode(),
       ],
   )
   ```

2. **Size variables.** Each level takes `size`, a column summed over the rows of a group, and the outer level optionally `data`, a table with one row per state for values that do not add up from the county rows. Leaving out `size` means equal states or equal counties (except in the grouped tilegram, where a state's area is its number of counties). Which combination applies follows from the two columns and the county type:

   | State `size` | County `size` | County type | Meaning |
   |---|---|---|---|
   | population | population | any | same count |
   | gdp | employment | space-filling | state GDP split over the counties by employment, with a warning that county areas are comparable across states only if employment is a good proxy |
   | none | population | any | equal states, county shares |
   | population | teachers | symbols | state area and a separate county symbol size |
   | population | none | any | equal counties |

3. **Explode and compaction are pipeline stages**, next to `Level`, and each can appear before the first level, between the levels or after the last one.

   | | Before the first level | Between the levels | After the last level |
   |---|---|---|---|
   | `Explode` | moves the input states apart | moves the state cartogram apart, so the counties are computed with room around each state | moves each state with its counties |
   | `Compact` | rounds the input counties, areas unchanged | rounds the state polygons, areas unchanged; the counties are then laid out in them | rounds the finished counties if they are contiguous, areas unchanged; state borders move with them |

   - A stage that cannot run raises before anything is computed; which types allow a stage is a hardcoded list.
   - A stage between the levels rules out one step: flow + flow raises, pairs with a succession use it.
   - If states overlap at the end and there is no `Explode` stage, one is added with no gap. `Explode(False)` turns this off.

4. **Result.** The final geometry is stored as GeoDataFrames; Cartogram objects stay on the steps that produced them, per group where a level is run per group.

   ```python
   result.members             # the input rows, final geometry
   result.groups["state"]     # one row per state, final geometry
   result.steps[0].result     # the Cartogram object(s) of a step, as they were at that step
   ```

   - `groups` has one GeoDataFrame per `by` column, outermost first whatever the execution order, so a third level can be added later without a breaking change. Each table carries the keys of the levels above it.
   - A group's geometry is the shape of its state-level symbol or cell where its members lie within it, and otherwise the union of its members.
   - `area_error_pct` is provided only for the cartogram types for which it is defined and useful (not, for example, tiles), measured on the final geometry relative to the parent.
   - `plot()` draws members with group borders or symbols. Save and load cover `groups`, `members` and the step definitions, not the Cartogram objects on the steps.
   - Tilegram export from the result is not part of the first version.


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

## Tiles

160 tiles, about 413,000 people per tile, with the existing `tiles` layout.

![Eight nested cartograms with tiles: tile states with Voronoi, treemap, circle and tile counties, and tile counties inside flow, non-contiguous, Voronoi and circle states](tiles.png)

- **Tiles for the states** behave like the other state types: the union of a state's tiles is its shape, and Voronoi or treemap counties fill it.
- **Tiles for both** share one lattice: the state's tiles are handed out to its counties.
- **Tiles for the counties** work inside every state type, by filling the state with Voronoi cells first and running the tiles layout on those.
- **Small counties get no tile:** 171 of the 238 here. This is inherent to counting in whole tiles and needs a warning that names them. It makes tiles a good member type for members of similar size (congressional districts) and a poor one for counties.
- Each state gets its own lattice, so tiles of neighboring states do not line up and can overlap, and a narrow state can break into pieces (Idaho).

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
    members="treemap",                                         # or "voronoi", "circles", "tiles"
)

nested = explode_geodataframe(nested, distance=50_000, group_by="State Name")  # optional
```

## Effort

| step | content | size |
|---|---|---|
| 1 | `create_nested_cartogram` with Voronoi, treemap, circles and tiles for the members; a warning for members without a tile; a warning that names `explode_geodataframe` when groups overlap; tests; how-to page with the grid above | one medium PR. Most of it is matching groups to shapes and placing members inside a shape that is not their own |
| 2 | Flow for the members | needs a flow that holds the outline fixed, to be useful. A study first |
| 3 | One lattice for tile members across all groups, so that tiles of neighboring groups line up | not looked at |

Step 1 is proposed for 3.0.0.

## Not tested

Dot density, a different size variable per level, maps on the sphere, animation, and more than 7 groups.
