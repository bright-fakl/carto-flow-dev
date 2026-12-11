---
title: "Areas on the earth: one projection per region (sphere cartograms, phase 2)"
description: local_equal_area=True on the noncontiguous cartogram, partitions and dot density processes each region in its own equal-area projection; also how longitude/latitude results can be drawn.
kind: pr
pr: 246
url: https://github.com/bright-fakl/carto-flow/pull/246
issue: 89
topic: noncontiguous, proportional
project: carto-flow
branch: feat/sphere-per-region
base: feat/sphere-helpers
date: 2026-12-10 03:30
before: feat/sphere-helpers
after: feat/sphere-per-region @ 48621b7
related: sphere-helpers-pr, sphere-cartograms-study
inputs: Natural Earth world countries and US states (bundled).
---

## Figures

figure: fig_noncontiguous.png — Noncontiguous world cartogram by population. Longitude/latitude as plane coordinates: area error on the earth mean 13.5 %, max 82 %. Equal-area cylindrical: mean 0.003 %, max 0.029 %. local_equal_area=True: mean and max 0.002 %.

figure: fig_seam.png — Regions at the antimeridian, scaled to a quarter of their area. Planar (cylindrical): parts move toward a center elsewhere on the map (Fiji leaves the view, Antarctica bends). With local_equal_area each region stays around its own center. The line in Antarctica is the split edge at 180, present in the input too.

figure: fig_partition.png — partition_geometries with a share of 0.3.

figure: fig_dots.png — Dot density of Russia. Sampling in longitude/latitude puts too many dots in the north; with local_equal_area the dots are uniform per area.

figure: fig_states.png — US states in Albers, noncontiguous cartogram: planar and local_equal_area look the same.

## Area fractions on the earth, share 0.3

| Region | shrink, lon/lat | shrink, local | split, lon/lat | split, local |
|---|---|---|---|---|
| Canada | 0.330 | 0.299 | 0.299 | 0.300 |
| United States | 0.330 | 0.300 | 0.212 | 0.300 |
| Russia | 0.300 | 0.299 | 0.320 | 0.300 |
| Greenland | 0.312 | 0.300 | 0.288 | 0.300 |
| Brazil | 0.301 | 0.299 | 0.306 | 0.300 |
| Australia | 0.302 | 0.300 | 0.301 | 0.300 |

The shrink values are within its default tolerance of 1 %.

## What changes

- `create_noncontiguous_cartogram`, `partition_geometries` and `generate_dot_density` take `local_equal_area=False`. Default results are unchanged.
- With True: input in longitude/latitude or any projection; output in longitude/latitude, split at 180; `source` of the noncontiguous result is the longitude/latitude input; `reference_density` is in value per square meter; `simplify` and split `tol` are in meters.
- A region split at 180 is joined (to 1 m) before processing. Edges of longitude/latitude input are taken between the projected vertices.

## Choices for you to judge

- An argument on each function, named `local_equal_area`, instead of a wrapper (the three return types differ) or the plan's name `sphere`.
- A region must be smaller than a hemisphere; this is documented, not checked.
- `plot_partitions` colored by area still uses planar area, which for longitude/latitude output is in square degrees. Not changed.
- PR 240 edits the same three functions; whichever merges second needs a conflict resolution.

## Rendering longitude/latitude results

figure: fig_rendering.png — The same partition result on Equal Earth maps and on an orthographic globe.

| View | Seam at 180 | Far side | Tested |
|---|---|---|---|
| geopandas, equal-area world map, lon_0=0 | data split at 180 draws cleanly | none | yes |
| geopandas, world map with another lon_0 | polygons crossing lon_0+180 become bands; cut there first | none | yes |
| geopandas, orthographic | split edges are invisible except as outlines | to_crs alone leaves gaps and broken shapes; clip to the visible hemisphere first | yes |
| cartopy (Orthographic, EqualEarth) | handled when the data are declared as PlateCarree or Geodetic | clipped by the library | no, not installed |
| plotly (geo, orthographic projection) | handled on the sphere; polygon winding must follow d3 (clockwise exterior), or a polygon fills the rest of the globe | clipped by the library; drag to rotate | no, not installed |
| MapLibre globe, pydeck GlobeView | split polygons are the safe input; pydeck GlobeView is marked experimental | hidden by the 3D view | no, not installed |

`to_lonlat(..., split=False)` keeps polygons whole with longitudes beyond 180, for tools that work on the sphere. Equal Earth is for display; areas stay equal. No rendering dependency was added.

## Verification

Full suite before the type-annotation fix: 2308 passed, 2 skipped, 4 xfailed; the affected test files after it: 101 passed. mypy, deptry and pre-commit are clean.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).

Conflicts with PR 240 are resolved. In `partition_geometries`, empty geometries are rejected first, then the regions are projected, then invalid polygons are repaired, leaving polygons collapsed to a point alone. A new test covers point polygons with `local_equal_area=True` in all three functions, also at longitude 180.
