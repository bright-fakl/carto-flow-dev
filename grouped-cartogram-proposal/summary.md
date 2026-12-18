---
title: "Proposal: grouped cartograms and subdivision"
description: Two functions in place of a nested-cartogram pipeline. One runs any cartogram on groups and moves their members along; one fills each shape with its members.
kind: proposal
topic: nested cartograms
project: carto-flow
date: 2026-12-18
inputs: No new runs. The page builds on the pair comparison of pull request 331 and the group-by-members how-to.
---

For [issue 209](https://github.com/bright-fakl/carto-flow/issues/209). A [test implementation](https://bright-fakl.github.io/carto-flow-dev/grouped-cartogram-test/) exists. It would replace `create_nested_cartogram` and its `steps` list, which is merged but not released.

## Why

A list of steps implies that every sequence gives a meaningful map. Many of the [pairs](https://bright-fakl.github.io/carto-flow-dev/nested-cartogram-pairs/) run but read poorly, and most of the design questions came from supporting arbitrary sequences. The work that is tedious to do by hand is narrower: preparing group data with members that move along, and filling shapes with their members.

## Grouped cartogram

```python
result = create_grouped_cartogram("flow", counties, by="State Name", size="Population",
                                  landmarks=cities, options=...)
result.cartogram   # the object the cartogram function returns
result.groups      # one row per state: shape and size
result.members     # the counties, moved with their state
result.landmarks   # the user's own landmarks, moved
```

1. Dissolve the members to group shapes and sum `size` per group, or read it from a `data` table with one row per group.
2. Check that every member has a group and every size is valid.
3. Call the cartogram function once, with the members as landmarks. Other arguments pass through unchanged.
4. Return the groups and the moved members with their original columns and index.

It does not add steps, repair results or change defaults. Separating overlapping shapes and compaction stay separate calls by the user.

### User landmarks

The function needs `landmarks` for the members, and a user can pass landmarks of their own.

- Both sets go into one call, concatenated, and are split again by position. No column is added, so user columns cannot collide.
- `result.landmarks` holds only the user's rows, with their columns and index.
- `result.cartogram` must show only the user's rows too, or plotting and saving it would include the members. The function sets its landmarks to the user's rows. For a flow cartogram this applies to every stored snapshot.

The alternative is named landmark sets in every cartogram function. That is a larger API change for the same result.

### Differences between the cartogram functions

| Cartogram | Size argument | Takes landmarks | Moved landmarks |
|---|---|---|---|
| Flow | `column` | yes | `get_landmarks()` |
| Voronoi | `weights` | yes | `.landmarks` |
| Symbol | `size` | yes | `.landmarks` |
| Non-contiguous | `column` | no | none |

To add:
- `landmarks` for non-contiguous cartograms: each landmark is scaled about the same center and by the same factor as the region it lies in (the part, with `multipart="parts"`).
- `.landmarks` on flow and non-contiguous results.

## Subdivision

```python
members, landmarks = subdivide(result.groups, result.members, by="State Name", size="Population",
                               method="voronoi", landmarks=result.landmarks)
```

Each parent shape is filled with its children. The positions of the moved children start the fill. The output has the form of the input, so it can be the parents of the next call. Landmarks are moved from the old child outlines into the new shapes.

| `method` | Fill | State |
|---|---|---|
| `"voronoi"` | Weighted Voronoi cartogram with the parent as `boundary` | the existing function covers it |
| `"proportional"` | Treemap split of the parent with `split(..., strategy="treemap")` | the existing function covers it, not tried per group |
| circles | Circles packed inside the parent | not possible yet: the packing does not keep circles inside `boundary`, and their total area is about that of the parent |

A flow cartogram needs no subdivision: morph the lowest level and dissolve upward ([how-to](https://bright-fakl.github.io/carto-flow-dev/size-groups-by-members/)).

## Three levels

```python
result = create_grouped_cartogram("circles", counties, by=["Region", "State Name"], size="Population")
states, counties_moved = subdivide(result.groups, result.states, by="Region", size="Population",
                                   landmarks=result.members)
filled, _ = subdivide(states, counties_moved, by="State Name", size="Population")
```

With two columns in `by`, the lower ones are dissolved at the start and carried as landmarks together with the members. The name under which the result holds an intermediate level (`result.states` above) is open.

## What changes in the existing work

- `create_nested_cartogram`, `Level`, `Explode` and `Compact` (pull request 325) are removed before 3.0.0.
- Pull request 331 is closed. Its landmark mesh guard and the parts of its tests that apply move to the new work.

## Order of work

1. Landmarks for non-contiguous cartograms, and `.landmarks` on all results.
2. `create_grouped_cartogram`.
3. `subdivide` with Voronoi, then proportional.
4. Circles inside a shape, as a separate issue.

## Landmarks API

Under discussion; not implemented. Today every cartogram takes one GeoDataFrame of landmarks, so the wrapper concatenates members and user landmarks and splits them again.

```python
result = create_flow_cartogram(states, "pop", landmarks={"cities": cities, "_members": counties})
result.landmarks["cities"]
```

- **A dict of named sets.** Each set has its own geometry types and columns and comes back under its name. One GeoDataFrame is still accepted and returns one GeoDataFrame.
- **Names with a leading underscore are transient.** A flow cartogram does not record them in its snapshots; only the final positions are kept. They are not plotted unless asked for. This saves memory for member polygons, which have many vertices.
- **For the wrapper** the members become `"_members"`: no concatenation, no splitting by position, and no editing of the returned cartogram.
- **The same dict** would be accepted by `compact_coverage`, `explode_geodataframe` and `subdivide`.

To decide:
- **Underscore or explicit option.** The alternative is `LandmarkSet(counties, history=False)`. It is clearer and could set history, plotting and saving separately, at the cost of a new class. The underscore is enough if one property is all that is needed.
- **Saved files.** Named sets change the file format; files with a single set must still load.
- **Animations** can only show sets that are recorded.

## Open questions

- **Exploding circle groups.** `explode_geodataframe` takes no landmarks, so members would stay behind. Proposed: add `landmarks` to it, as `compact_coverage` has.
- **Accuracy of a second move.** Subdivision moves user landmarks by the outlines alone. A user's point follows its county, and a Voronoi fill can move the county far inside its state.
- **Names** of the two functions and of the result.
- **Clustered circles** (one cluster per group, no group shape drawn) need circle fill followed by an explode by group. They are outside the first version.
