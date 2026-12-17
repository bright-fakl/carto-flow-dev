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
after: Group levels can be Voronoi, circles, tiles or flow, and member levels also non-contiguous. All 20 pairs run.
inputs: The 217 counties of the nine Northeast states by population, and 148 world countries with more than 2 million people, grouped by continent, in an equal-area projection.
---

## Counties in states, all pairs

![Twenty maps of the Northeast: rows are the state cartogram type (Voronoi, circles, tiles, flow), columns the county type (Voronoi, circles, tiles, non-contiguous, flow).](pairs.png)

All 20 pairs run in 0.2 to 6.3 seconds. Each level is one call to the cartogram of that type, with the previous level's output as input and no adjustment in between. The county area errors of Voronoi members are at most 0.9 %.

- Flow counties are computed per state from the counties as they were mapped into the state's shape. The median error is 0.5 to 1 %. Island counties have large errors (Richmond County 680 %, Dukes County 282 %, Nantucket County 200 %) and the flow stalls in New York, Massachusetts and Rhode Island. The cause is the mapping: a state with islands has a cell without islands, so the island parts of the counties are placed by a rule and leave gaps and overlaps along the coast (up to 2 % of the shape in Maine, 10 % in Rhode Island; single-part states such as Vermont and Pennsylvania have at most 0.01 %). Fixing this needs the correspondence of parts in the landmark mapping (issue 328). The flow warns about long segments and low vertex density; densifying the input is up to the user.
- Circles and non-contiguous counties are computed in one run for all counties, with the symbol layout's defaults (Dorling: total circle area equals the area of the boundary, free packing, radial expansion). The circles of an edge state such as Maine end up away from their tile: the distance of its circle group from the tile is 1.9 times the tile width, the median over the states is 0.35. Non-contiguous counties with the default reference (the densest region) are nearly invisible, because the densest county sets the scale; the `options` of the level can set another reference.
- Tiles counties are small because they are sized by population.

## Circles per group (prototype, not in the pull request)

![Six maps of the Northeast with circle counties: tile states and Voronoi states, in one run for all counties, in one run per state, and per state followed by an explode of the circles.](circles-per-group.png)

One run per state inside the shape of the state puts each circle group near its tile (largest distance from the tile 0.5 tile widths with tile states, against 1.9 in one run). The total circle area is the area of the tile, so the circles spill over it (about half of the circle area lies in the own tile) and circles of neighboring states overlap (7 % of the circle area with tile states, 25 % with Voronoi states). An explode of every circle on its own (10,000 iterations; the default of 1,000 is not enough) removes the overlaps.

![Six maps of the Northeast with circle counties: per state followed by an explode of the circles, and in one run with group cohesion of 0.5 and 2.0, for tile states and Voronoi states.](circles-grouped.png)

The circles of neighboring states intermingle where they spill over the tiles. Overlap between the convex hulls of the circle groups of neighboring states, the mean over the pairs that overlap: per state with explode 0.22 (tile states) and 0.34 (Voronoi states). Group cohesion in one run (`group_weight` 0.5 and 2) keeps the groups apart (0.16 and 0.03 with tile states, 0.08 and 0.06 with Voronoi states) but pulls them away from their tiles: the largest distance from the tile is 3.9 and 6.7 tile widths with tile states.

## Countries in continents

![Four maps of the world: continents as Voronoi, circles and flow with Voronoi countries, and Voronoi continents with circle countries.](world.png)

The same code runs on a different hierarchy. Circle continents with Voronoi countries reach a maximum country error of 0.9 %. Voronoi countries reach 24.8 % (Voronoi continents) and 557 % (flow continents); these are the weighted Voronoi area failure on the smallest countries (issue 326, [PR 329](https://github.com/bright-fakl/carto-flow/pull/329)), not a property of the nesting. Without the 2 million people filter, the full set of 175 countries spans eight orders of magnitude in population and the Voronoi solve does not converge.
