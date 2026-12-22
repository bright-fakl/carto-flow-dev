---
title: "Proposal: nested cartograms"
description: Design of a two-level cartogram with its own cartogram type for the groups and for the members of each group. Supported combinations, size variables, API and result.
related: grouped-cartogram-proposal
kind: proposal
topic: nested cartograms
project: carto-flow
date: 2026-12-16
inputs: Counties of US states, grouped by state, sized by population. Figures are from prototypes.
status: superseded
closed: 2026-12-22 00:01
---

For [issue 209](https://github.com/bright-fakl/carto-flow/issues/209). Not implemented.

A nested cartogram has two levels: **groups** and the **members** of each group, each with its own cartogram type. This page uses states and counties as the example; the feature applies to any grouping.

## Principles

- **The output of one level is the input of the next.** A later level does not reach back to the original geometry.
- **A level may compute shared settings from its whole input**, such as one symbol scale. The layout within a group sees only that group. Styling runs once, on the combined result.
- **A level's area guarantee survives a later step only if that step treats each group uniformly.** This is what decides between top-down and bottom-up.

## Three ways to compute it

| | How | Used for |
|---|---|---|
| Top-down | the state cartogram first, then a county cartogram inside each state | Voronoi, circle, tile and flow states |
| Bottom-up | a county cartogram inside each input state first, then each state is moved and scaled as a whole | non-contiguous states |
| One step | one run on all counties | flow + flow; the grouped tilegram; optional for Voronoi + Voronoi and circles + circles |

## Top-down

The state cartogram returns one shape per state. The county level gets its input by mapping the counties from the input state into that shape, **before** the county cartogram runs, so the county areas are not affected by the mapping.

- **Flow states** move the counties along with the flow, using the existing `landmarks` of the flow cartogram.
- **Voronoi, circle and tile states** have a new shape. The counties are mapped into it with the outline-matching map that Voronoi cartograms use for landmarks, as points or as polygons.

![Washington, California and Arizona: input counties, counties mapped into the state's Voronoi cell, a non-contiguous cartogram of the mapped counties, and the same after explode](warped-counties.png)

What each county type receives and does:

| Counties | Receive | County cartogram |
|---|---|---|
| Voronoi | a point per county | cells inside the state shape |
| Treemap | values only | rectangles inside the state shape |
| Circles | a point per county | packed from those points without a border constraint |
| Tiles | a point per county | tiles layout with the state shape as boundary: tile size is shape area / number of tiles, using the tiles that overlap the shape most. Tile size can differ between states |
| Non-contiguous | the mapped county polygons | scaled per county, then exploded within the state |
| Flow | the mapped county polygons | flow per state, free to change the state's outline |

What differs by state type:

| States | State shape | Notes |
|---|---|---|
| Voronoi | the state's cell | circle counties use one scale for the whole map; non-contiguous counties too |
| Circles | the state's circle | flow counties change the outline, so those states do not end up as circles |
| Tiles | the state's symbol as drawn, one tile per state; the full tile without a state size variable | circle and non-contiguous counties: default is one scale for the whole map (warn on overflow), option to fit each state to its own symbol (not comparable between states). Flow counties keep the symbol's area by default, with an option to rescale to one map scale |
| Flow | the morphed state | Voronoi and treemap counties run in the final outline and are exact. Flow counties are computed in one step by default, or per state after the state flow |

## Bottom-up

The county cartogram runs in each input state at input size. The results are assembled into one row per state (county geometries as interior, optionally the input state boundary as outline), and a non-contiguous cartogram of those rows moves and scales each state as a whole. **Any county type is supported.**

- With the same count, a proxy count, equal states or equal counties, outline and interior are scaled together, with the area measured on the interior. For circle counties this puts all circles on one scale and keeps each state's circles together.
- With a different county count as symbol size, only the outline is scaled. The symbols move with their state and keep their map-wide scale, with a warning if they do not fit.

No other state type is supported bottom-up. Voronoi, circle and tile states replace the incoming outline, so the finished counties would have to be warped (county areas are lost) or moved in unchanged (they do not fit). A flow keeps relative areas within a state only approximately, and top-down gives the same pair exactly.

## One step

| Pair | Default | One step |
|---|---|---|
| Flow + flow | one step | the two levels are reduced to one target area per county and the existing flow runs once. Succession is available as an option, for example to compact or explode the states before the counties are computed |
| Tiles + tiles, no state size | one step | the existing grouped tilegram: one tile per county, so a state's area is its number of counties |
| Tiles + tiles, with state size | succession | not available (`tile_count` with `group_by` is out of scope) |
| Voronoi + Voronoi | succession | optional: the existing `group_by` with contiguity repair, which can leave states split; warn and name them |
| Circles + circles | succession | optional: the existing `group_by` with `group_weight`, which can leave states intermingled; warn and name them. No state size variable |

Flow and Voronoi one-step results, each next to the same result exploded by state, with a grouped tilegram:

![Three one-step results on counties, each next to the same result exploded by state: flow, Voronoi with group_by, grouped tilegram](onestep.png)

## Size variables

Size variables are counts that add up from counties to states. Ratios go into color.

| | State `size` | County `size` | County type | How it reads | Counties comparable across states |
|---|---|---|---|---|---|
| 1. Same count | population | population | any | area is population at both levels | yes |
| 2. Proxy count | GDP | employment | space-filling | state GDP, split over the counties by employment. Warn that this assumes employment is a good proxy | as far as the proxy holds |
| 3. Equal states | none | population | any | how each state's population is distributed over its counties | no |
| 4. Area and symbol size | population | teachers | symbols | state area is population, county symbols are teachers at one map-wide scale | yes, by symbol size |
| 5. Equal counties | population | none | any | state population, and the number of counties per state | no |

Two different counts cannot both be shown by areas: space-filling counties get their area from the state. Case 2 is the only reading of that combination, hence the warning.

## API

```python
result = create_nested_cartogram(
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

- `steps` is in execution order: top-down lists the state level first, bottom-up the county level first. Exactly two levels for now. There is no direction argument.
- `Level` takes the cartogram type, optionally that type's options, `size`, and for the state level `by`, the column that defines the states.
- `size` is summed over the rows of a state. State values that do not add up from the counties come from a table with one row per state, passed as `data`. Leaving out `size` means equal.
- `one_step=None` uses the default for the pair, `True` asks for one step and raises if the pair has none, `False` asks for succession.

### Explode and compaction

Both are pipeline stages and can appear before the first level, between the levels or after the last one.

| | Before the first level | Between the levels | After the last level |
|---|---|---|---|
| `Explode` | moves the input states apart | moves the state cartogram apart, so the counties are computed with room around each state | moves each state with its counties |
| `Compact` | rounds the input counties, areas unchanged | rounds the state polygons, areas unchanged; the counties are then laid out in them | rounds the finished counties if they are contiguous, areas unchanged; state borders move with them |

- A stage that cannot run raises before anything is computed. Which types allow a stage is a hardcoded list; `Compact` needs contiguous polygons.
- A stage between the levels selects succession, and raises together with `one_step=True`.
- If states overlap at the end and there is no `Explode` stage, one is added with no gap. `Explode(False)` turns this off.

Explode uses the existing `explode_geodataframe(..., group_by=...)`:

![Three nested cartograms with overlapping states, as computed, after explode with a small gap, and after explode with a large gap](separation.png)

It needs one fix. It pushes groups apart along the line between their centroids, so it separates intermingled groups but not a group that surrounds another:

![Three pairs of circle groups before and after explode: partly intermingled and fully intermingled groups are separated, a group surrounding another is not](explode-intermingled.png)

## Result

```python
result.members             # the input rows, final geometry
result.groups["state"]     # one row per state, final geometry
result.steps[0].result     # the Cartogram object(s) of a step, as they were at that step
```

- Final geometry is stored as GeoDataFrames. Cartogram objects stay on the steps that produced them, keyed by state where a level is run per state.
- `groups` has one GeoDataFrame per `by` column, outermost first, so a third level can be added without a breaking change. Each table carries the keys of the levels above it.
- A state's geometry is its state-level cell or symbol where the counties lie within it, and otherwise the union of its counties.
- `area_error_pct` is provided only for the cartogram types for which it is defined and useful, measured on the final geometry relative to the parent.
- `plot()` draws the counties with state borders or symbols. Save and load cover `groups`, `members` and the step definitions.

## Implementation

| PR | Content | Depends on |
|---|---|---|
| a | Explode: fallback direction when group centroids coincide, warning when groups still overlap | |
| b | Point input for symbol cartograms, with a boundary ([#318](https://github.com/bright-fakl/carto-flow/issues/318)) | |
| c | Landmarks in symbol cartograms, including polygon landmarks, which Voronoi cartograms also need ([#319](https://github.com/bright-fakl/carto-flow/issues/319)) | |
| d | `create_nested_cartogram` with steps, size rules and the result object, for one pair end to end: Voronoi states with Voronoi counties. Reviewed with figures before e, f and g start | a |
| e | The remaining top-down pairs | b, c, d |
| f | Non-contiguous states, bottom-up | d |
| g | One-step paths: flow, tiles, Voronoi, circles | d |
| h | Save and load, plotting, docs | e, f, g |

To settle during implementation:

- Islands and other detached parts in the outline-matching map, which currently uses the main part of a region.
- How well each pair works on real data. The decisions above are from reasoning and from prototypes of some pairs.

## Out of scope

- More than two levels.
- `tile_count` together with `group_by`.
- A flow with a fixed outline.
- State cartograms that only carry counties along for coloring, and county cartograms that are only exploded by state: both are single-level.
- Tilegram export from the nested result.
- `describe()`, which is [#317](https://github.com/bright-fakl/carto-flow/issues/317).
