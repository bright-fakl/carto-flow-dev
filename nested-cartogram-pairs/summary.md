---
title: "Nested cartograms: every top-down pair of types"
description: Group and member levels of any supported cartogram type, on counties in states and on countries in continents.
kind: pr
pr: 331
url: https://github.com/bright-fakl/carto-flow/pull/331
topic: nested cartograms
project: carto-flow
branch: feat/nested-top-down
base: main
date: 2026-12-16
before: "`create_nested_cartogram` supports Voronoi levels only."
after: Group levels can be Voronoi, circles, tiles or flow, and member levels also non-contiguous. All 20 pairs run. Explode and Compact act on one level.
inputs: The 217 counties of the nine Northeast states by population, and 148 world countries with more than 2 million people, grouped by continent, in an equal-area projection.
---

## Pipeline

Each level is one call to the cartogram of that type. A group level gets the union of the members of each group and carries the members into its shapes as landmarks. A member level runs once per group, on the members as they were mapped into the group's shape, with the shape as boundary where the type has one (Voronoi, circles, tiles). Nothing is adjusted between the steps.

`Explode` and `Compact` act on one level: `level="groups"` or `"members"`, by default the level computed last. The regions of the levels below move with it and the levels above stay in place. Circle groups overlap, so they get an `Explode()` after the group level; circle and non-contiguous members are not kept in their group shape, so they get an `Explode()` after the member level, in which the members of a group move together and the group shapes stay.

## Counties in states, all pairs

![Twenty maps of the Northeast: rows are the state cartogram type (Voronoi, circles, tiles, flow), columns the county type (Voronoi, circles, tiles, non-contiguous, flow). Circle states and circle or non-contiguous counties are followed by an explode of that level.](pairs.png)

All 20 pairs run in 0.3 to 6.6 seconds. The county area errors of Voronoi members are at most 0.9 %.

- Flow counties are computed per state from the counties as they were mapped into the state's shape. The error of island counties is large (Richmond County, Dukes County, Nantucket County), and the flow stalls in New York, Massachusetts and Rhode Island. The cause is the mapping: a state with islands has a cell without islands, so the island parts of the counties are placed by a rule and leave gaps and overlaps along the coast (up to 2 % of the shape in Maine, 10 % in Rhode Island; single-part states such as Vermont and Pennsylvania have at most 0.01 %). Fixing this needs the correspondence of parts in the landmark mapping (issue 328). The flow warns about long segments and low vertex density; densifying the input is up to the user.
- Circle counties are computed per state: the total circle area of a state is the area of its shape (Dorling), with the layout's default forces. Each state's circles end up around its shape; where they spill over, the explode of the members separates them from the circles of neighboring states.
- Non-contiguous counties are computed per state, so the reference density (the densest county by default) is that of the state. The densest county sets the scale and the others are small; the `options` of the level can set a numeric reference for one scale in all states.
- Tiles counties are small because they are sized by population.

## Explode of the members

![Six maps of the Northeast with circle counties for tile states and Voronoi states: per state with an explode of every circle, per state with an explode in which the circles of a state move together, and in one run for all counties.](circles-explode-by-group.png)

The middle column is what the pipeline does with `Explode()` after the member level. The explode moves the circles of a state together and leaves the tiles in place. It removes all circle overlaps and leaves almost no overlap between the convex hulls of the circle groups of neighboring states: 0.00 (one pair) with tile states and 0.01 (maximum 0.02, six pairs) with Voronoi states. An explode of every circle on its own leaves hull overlaps of 0.22 and 0.35, and one run for all counties 0.10 and 0.09 (mean over the pairs that overlap). The largest distance of a group from its tile is 0.49 tile widths with tile states and 1.04 with Voronoi states, where groups move away from each other; one run for all counties gives 1.86 and 0.92. The default of 1,000 iterations leaves some circle overlap; the figure uses 10,000.

## Countries in continents

![Four maps of the world: continents as Voronoi, circles and flow with Voronoi countries, and Voronoi continents with circle countries.](world.png)

The same code runs on a different hierarchy. Circle continents with Voronoi countries reach a maximum country error of 0.9 %. Voronoi countries reach 24.8 % (Voronoi continents) and 557 % (flow continents); these are the weighted Voronoi area failure on the smallest countries (issue 326, [PR 329](https://github.com/bright-fakl/carto-flow/pull/329)), not a property of the nesting. Without the 2 million people filter, the full set of 175 countries spans eight orders of magnitude in population and the Voronoi solve does not converge.

## Superseded

PR 331 is superseded by [PR 333](https://github.com/bright-fakl/carto-flow/pull/333) and closed. The landmark mesh guard is carried over.
