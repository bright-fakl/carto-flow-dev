---
title: "Voronoi cartogram: regions given as several rows"
description: "A region with several landmasses is given as one row per landmass, each with its own weight, and a column names the region."
kind: pr
pr: 330
url: https://github.com/bright-fakl/carto-flow/pull/330
topic: Voronoi region pieces
project: carto-flow
branch: feat/voronoi-region-pieces
base: main
date: 2026-12-16
before: A multi-part region has one generator, one weight and one cell, so its weight cannot be divided between the parts and landmarks on a detached part have no place of their own.
after: "`create_voronoi_cartogram(region_by=...)` takes one row per piece; each row gets its own weight and cell, and `to_regions()` returns the union per region."
inputs: The 3,108 counties of the 48 contiguous US states and DC, with Michigan as one row or as two landmass rows (weight is the summed county population), and 40 rows for countries of Asia and Oceania with several landmasses.
---

## Michigan: one row and two rows

![Four maps of the US: Michigan as one row and as two landmass rows, each without and with premorph, with the county polygons of Michigan as landmarks, colored by peninsula](michigan_full.png)

Weights are the state populations; for the two-row version, the sum of the county populations of each landmass. The county polygons are the landmarks, blue on the lower peninsula and orange on the upper one.

![Michigan: the input, and the cells with the landmarks for one row and for two rows, without premorph above and with premorph below](michigan_zoom.png)

With one row (middle), the cell has no part for the upper peninsula without premorph, and its counties are piled in a corner of the cell: 60 % of their area overlaps. With premorph the cell has two parts sized by land area, and the upper peninsula counties fill 26 % of the cell.

With two rows (right) each landmass has a cell of the size its population gives: the upper peninsula is 3 % of the state's weight and has 3 % of the state's cell area. Without premorph its 15 counties fill the cell (overlap 2 %, 97 % of their area inside the cell); with premorph the cell has a large triangular part and thin parts along the lake, and the counties fill 76 % of the cell. Counties of the lower peninsula end in the lower cell in all versions (at least 99.9 % of their area inside). The state-level area error is 0.00 % without and 0.03 % with premorph.

## Other inputs

![Three maps: countries of Asia and Oceania as rows, the cells and cities without premorph, and with premorph](world_asia.png)

Rows are landmasses of countries (parts of at least 5 % of the country area, smaller parts joined to the nearest one), weights are the square root of their areas; orange marks the 6 countries with several rows. All 45 cities inside the input rows end in the cell of the row that contained them, with and without premorph. Without premorph the row areas are within 0.04 % of their weights. With premorph the mean error is 4.6 %, which is the same without `region_by` (it comes from the premorph and the generator anchor, not from the regions).

## Contiguity with `group_by`

With `group_by` the repair counts the rows of a region as connected to each other. A test with four cells in a row, where the pieces of each region lie at the two ends, is left in place with `region_by` and permuted without it. On the US states grouped by census region, the groups are contiguous at the region level with and without `region_by`, as they already are without the repair.
