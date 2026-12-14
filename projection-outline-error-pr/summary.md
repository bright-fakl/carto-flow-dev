---
title: Error with advice when results reach beyond the outline of a map
description: Calls whose results cannot be returned in the input coordinate system now raise at once and say what to do. Check the message, and that such results can no longer be plotted either.
kind: pr
pr: 284
url: https://github.com/bright-fakl/carto-flow/pull/284
related: tiles-outline-prototype
issue: 280
topic: symbol
project: carto-flow
branch: fix/projection-outline-error
base: main
date: 2026-12-13 23:00
before: main @ bf760b9
after: fix/projection-outline-error
inputs: world countries (bundled) and two constructed squares at longitude 180
---

## Change

- With input in another coordinate system than the computation, shapes outside the outline of the map have no
  coordinates there. `create_flow_cartogram`, `CartogramWorkflow.morph`, `create_voronoi_cartogram` and
  `create_symbol_cartogram` now raise when called, not when the result is first read.
- The message names the rows and says to give the input in the projection of the computation, for example
  `gdf.to_crs("EPSG:8857")`, or to use `projection="sphere"` where the method has one.
- Vertices outside only by rounding are converted: an unmoved world map no longer fails for Fiji, Russia and
  Antarctica.

No figures, because no computed shape changes. Figures of the shapes outside the outline are on the
[tiles prototype page](../tiles-outline-prototype/).

## Judgement

- A result that could not be converted could still be plotted before. It is now lost, including after a long flow
  morph. A warning at creation and the error on reading would keep it.
- A tile layout of the world in longitude and latitude raises with the default arguments. The tiles prototype removes
  this case.
- `create_layout` is not checked and behaves as before.

## Calls tried on the world countries

| call | result |
|---|---|
| tile symbols, longitude and latitude | raises, 9 rows |
| tile symbols, Equal Earth input | returns Equal Earth |
| centroid symbols, `projection="EPSG:8857"` | raises, 1 row |
| flow cartogram, `projection="EPSG:8857"` | raises, 7 rows |
| Voronoi, `projection="EPSG:8857"`, default boundary | returns longitude and latitude |

## Verification

Full test suite: 2846 passed, 2 skipped, 4 xfailed, and two tests of `tests/test_projection.py` that expected the old
behavior, which were then updated and pass. mypy and pre-commit pass.
