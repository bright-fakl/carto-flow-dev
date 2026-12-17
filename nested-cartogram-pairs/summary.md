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

All 20 pairs run in 2 to 21 seconds. County area errors of the Voronoi and flow members are at most 9.9 %. Flow counties converge in every state.

- Circles and non-contiguous counties are computed once for the whole map at one scale, so they are not kept inside their state. Non-contiguous counties with the default reference (the densest region) are nearly invisible, because the densest county sets the scale; the `options` of the level can set another reference.
- Tiles counties are small because they are sized by population.
- Flow counties are computed per state from the counties placed in the state's shape, and the state outline then follows its counties.

## Countries in continents

![Four maps of the world: continents as Voronoi, circles and flow with Voronoi countries, and Voronoi continents with circle countries.](world.png)

The same code runs on a different hierarchy. Circle continents with Voronoi countries reach a maximum country error of 0.9 %. Voronoi countries reach 24.8 % (Voronoi continents) and 557 % (flow continents); these are the weighted Voronoi area failure on the smallest countries (issue 326, [PR 329](https://github.com/bright-fakl/carto-flow/pull/329)), not a property of the nesting. Without the 2 million people filter, the full set of 175 countries spans eight orders of magnitude in population and the Voronoi solve does not converge.
