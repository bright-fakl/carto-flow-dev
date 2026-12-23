---
pr: 399
kind: pr
title: "Draw map plots as a globe with orthographic(); center globe views on geometries"
description: projection=orthographic(center) draws any map plot as a globe, cut off at the horizon; view= of the globe functions takes geometries.
url: https://github.com/bright-fakl/carto-flow/pull/399
topic: symbol
project: carto-flow
branch: feat/globe-view-geometry
base: main
date: 2026-12-22
before: origin/main @ b528470
after: feat/globe-view-geometry @ 77661bf
inputs: World countries (Natural Earth, bundled); tile layout on the sphere and flow cartogram, both sized by pop_est.
---

## What changes

Map plot functions take `projection=`; the globe functions `plot_globe` and `to_globe_html` take `view=`.

- `orthographic(center)` is new: the coordinate system of an orthographic projection centered on `(lon, lat)`, a
  geometry, a GeoSeries or a GeoDataFrame, to pass as `projection=`.
- `view=` of `plot_globe` and `to_globe_html` takes the same values.
- Plots with an orthographic `projection` cut shapes off at the horizon.
- `plot_tiling` of a tile layout on the sphere draws an ocean disk and a graticule with such a projection.

## Before and after

The input outlines in the same view are on the left, the plot with `projection=` centered on Kenya on the right.
Before, the projection is given as a PROJ string, which main accepts.

### plot_tiling

Before: tiles that reach behind the horizon are left out; no ocean disk or graticule.

![Before: plot_tiling](tiling-before.png)

After: `projection=orthographic(world[world.name == "Kenya"])`.

![After: plot_tiling](tiling-after.png)

### Flow cartogram

Before: a shape that reaches behind the horizon loses the vertices there and is closed by a straight edge.

![Before: flow cartogram](flow-before.png)

After: the shape is cut along the horizon.

![After: flow cartogram](flow-after.png)

## Behavior

- Polygons and lines are clipped to the visible side; shapes wholly behind it are empty. A plot with all shapes behind
  it raises `ValueError`.
- Points and labels behind the horizon are not drawn.
- Animations keep the number of vertices: vertices behind the horizon are moved onto it, and a shape wholly behind it
  has all its vertices in one point.
- The ocean disk and graticule are drawn by `plot_tiling` only; other plots are the flat map in the orthographic
  projection.
- In the default style the edges of empty tiles are close to the page color, so they are faint, as on the flat map.

## Also fixed

- `plot_globe` of a categorical column raised `ValueError` with a `{category: color}` dict as `cmap`.
- The visible side that `plot_globe` clips with was in two parts along a meridian.
