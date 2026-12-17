---
title: "Landmarks in symbol cartograms, and polygon landmarks"
description: Points and polygons are placed in the symbols or cells of their regions.
kind: pr
pr: 322
url: https://github.com/bright-fakl/carto-flow/pull/322
topic: nested cartograms
project: carto-flow
branch: feat/symbol-landmarks
base: main
date: 2026-12-16
before: Symbol cartograms have no landmarks. Voronoi cartograms take point landmarks only.
after: Both take points and polygons as landmarks and return them placed in the symbol or cell of their region.
inputs: The 48 contiguous US states sized by population, with 12 random points per state as point landmarks and each state cut into up to six pieces as polygon landmarks.
---

![Four rows of two maps: the input with point landmarks and with polygon landmarks, and the same landmarks placed in circles, in hexagonal tiles and in Voronoi cells](landmarks.png)

Each state is cut into pieces by a 3 by 2 grid and the pieces are colored by grid position, so that it is visible whether north stays north and west stays west. The pieces stand in for counties.

Areas are not preserved by the mapping. In nested cartograms this does not matter, because the mapped counties are the input of the county-level cartogram, which sets the areas.

This is pull request c of [issue 209](https://github.com/bright-fakl/carto-flow/issues/209), and closes [issue 319](https://github.com/bright-fakl/carto-flow/issues/319).
