---
pr: 399
kind: pr
title: "Center globe views on geometries and draw plot_tiling on a globe"
description: view= takes geometries as well as (lon, lat), and plot_tiling of tiles on the sphere takes view= and draws a globe.
url: https://github.com/bright-fakl/carto-flow/pull/399
topic: symbol
project: carto-flow
branch: feat/globe-view-geometry
base: main
date: 2026-12-22
before: origin/main @ e55d04c
after: feat/globe-view-geometry @ fbe0eaa
inputs: World countries (Natural Earth, bundled); tile layout on the sphere sized by pop_est.
---

## What changes

- `view=` of `plot_globe` and `to_globe_html` takes `(lon, lat)`, or a geometry, GeoSeries or GeoDataFrame, and
  centers on its central point on the sphere.
- `plot_tiling` of a tile layout on the sphere takes the same `view=` and draws the tiles and symbols on a globe, with
  ocean, graticule and clipping at the horizon.

## Before and after

The input outlines in the same view are on the left.

Before: a globe needed an orthographic `projection` string; tiles that reach behind the horizon were left out, and
there was no ocean disk or graticule.

![Before: orthographic projection](before.png)

After: `view=(20, 30)`.

![After: view as longitude and latitude](after.png)

## View centered on a country

![View centered on Kenya](country.png)

## Behavior

- Geometries without a coordinate system are taken as longitude and latitude; projected data is converted.
- `ValueError` for no geometry, and for geometries without a center (more than half of the sphere, or parts on
  opposite sides).
- `view` with `projection`, and `view` on a flat layout, raise `ValueError`.
- Empty tiles have the same style values as on the plane. In the default style their edges are close to the page color,
  so they are faint; `tile_edgecolor` makes them stand out.

## Also fixed

`plot_globe` of a categorical column raised `ValueError` with a `{category: color}` dict as `cmap`.
