---
title: "Nested cartograms: Voronoi states with Voronoi counties"
description: A cartogram of states by population and, inside each state, a cartogram of its counties by population.
kind: pr
pr: 325
url: https://github.com/bright-fakl/carto-flow/pull/325
topic: nested cartograms
project: carto-flow
branch: feat/nested-cartogram
base: main
date: 2026-12-16
before: There is no function for cartograms with two levels.
after: "`create_nested_cartogram` takes a list of steps: two levels, and explode or compaction stages before, between or after them."
inputs: The 3,108 counties of the 48 contiguous US states and DC, sized by population at both levels, with the default settings, which include `premorph` on the state level.
---

## Result, and the stages

![Six maps: the input counties, the nested Voronoi cartogram, the same with compaction between the levels, with the states exploded at the end, with compaction at the end for the Northeast, and the first result colored by population density](stages.png)

Compaction at the end is shown for the Northeast only. On all 3,108 counties it did not finish within about eight minutes and was stopped ([issue 327](https://github.com/bright-fakl/carto-flow/issues/327)).

## One level

![Four maps: states sized by population with the counties mapped into them unsized, the same with compaction and exploded states, the Northeast counties sized by population without states, and the same with every county moved apart](one-level.png)

Either level can be left out. With only the state level, the counties are mapped into the new state shapes and are not sized. With only the county level, there are no groups and `Explode` moves every county on its own. In the lower left map the colors are added by the figure to show the state of each county; the counties are not grouped by state.

## Position of the states

![Three maps with state abbreviations: the input, the nested cartogram without premorph, and the nested cartogram with premorph](premorph.png)

A Voronoi state level runs with `premorph` by default. Without it, the Voronoi relaxation moves the states far from their positions: the median state moves 690 km and Pennsylvania 1,020 km, to the Great Lakes. With `premorph=True` on the state level the median is 350 km and Pennsylvania moves 320 km. Both take about the same time.

## States with several main parts

![Michigan: the input, the counties mapped into the state cell, and the nested cartogram, with Upper Peninsula counties in red](michigan.png)

A state such as Michigan has a cell with two main parts, one for each peninsula. The counties are mapped part by part, so the Upper Peninsula counties go to the upper part of the cell (middle). Before this fix they were mapped through the lower part only, piled on top of each other (30 % overlap) with the upper part empty. The Upper Peninsula part of the cell is a thin crescent, so those counties become thin strips.

With both levels (right), the upper part of the cell is mostly filled by cells of lower-peninsula counties, because the cell parts are sized by land area and the counties by population: the Upper Peninsula is 25 % of the cell and its counties hold a few percent of the population.

## Counties up close

![Texas, Illinois, Georgia and Pennsylvania: the counties in the input above, and the county cells of the nested cartogram below](states.png)

The county cartogram of a state can fail to reach its areas with the default 30 relaxation steps, typically when populations differ by orders of magnitude. Such a state is rerun with 5 and then 0 steps. The same failure occurs in `create_voronoi_cartogram` without nesting ([issue 326](https://github.com/bright-fakl/carto-flow/issues/326)). In this run that happened for 4 of 49 states: Illinois, Michigan and Texas with 5 steps, Alabama with none.

All counties are within 1 % of their target area. The shapes in Texas and Illinois are much less regular than in Georgia and Pennsylvania: a few counties hold most of the population, and the small ones around them become thin cells.

This is pull request d of [issue 209](https://github.com/bright-fakl/carto-flow/issues/209).
