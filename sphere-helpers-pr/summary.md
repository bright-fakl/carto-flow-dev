---
title: "Areas on the earth: equal-area helpers (sphere cartograms, phase 1)"
description: New helpers convert a result on an equal-area projection to longitude and latitude with unchanged areas, split at the antimeridian, and measure areas on the ellipsoid; a warning flags projections that are not equal-area.
kind: pr
pr: 245
url: https://github.com/bright-fakl/carto-flow/pull/245
issue: 89
topic: infra, flow, noncontiguous
project: carto-flow
branch: feat/sphere-helpers
date: 2026-12-10 02:00
before: main @ 6d710ab (no helpers; only longitude/latitude input gives a warning)
after: feat/sphere-helpers @ 2ad7095
related: sphere-cartograms-study
inputs: Natural Earth world countries (bundled), Africa subset with population.
---

## Figures

figure: fig_antimeridian.png — A map centered on 150 E back to longitude and latitude. Left, to_crs: polygons that cross 180 become bands across the map. Right, to_lonlat: split at 180. Parts that cross the cut of the source projection (30 W, for example Greenland) are left out of both panels.

figure: fig_edges.png — Squares of 2000 km in a polar azimuthal projection. Converting the vertices only gives an area error of up to 1.21 %; adding vertices in the plane first removes it.

figure: fig_africa.png — Flow cartogram of Africa on an equal-area projection, converted back and checked on the earth. Planar errors: mean 1.36 %, max 6.56 %. Geodesic errors: mean 1.37 %, max 6.56 %.

## What changes

- New in `carto_flow.geo_utils`: `equal_area_crs`, `to_lonlat`, `geodesic_area`, `check_geodesic_areas`, `area_distortion`.
- `validate_geometries` (and the functions that call it) warns for a projected CRS when the ratio of true to planar area varies by more than 2 % between the regions.
- `create_noncontiguous_cartogram` gave the geographic-CRS warning twice; it now gives it once.
- How-to page "Cartograms for global data". No cartogram output changes.

## Investigation I1: output format at the antimeridian

Decision: `to_lonlat` splits at 180 by default (valid polygons, plottable, the form GeoJSON requires); `split=False` keeps each polygon in one piece with longitudes beyond 180, for globe views. The projected result stays with the caller, unchanged.

The result classes, their plots and `save` keep projected coordinates, so they are not affected. `to_geojson(to_wgs84=True)` converts vertices only: for a map centered on 150 E it writes 4 parts that span more than 180 degrees of longitude (`to_lonlat`: 0). This is existing behavior and is not changed here.

## Investigation I2: sphere or ellipsoid

Decision: measure on the ellipsoid of the input CRS; `equal_area_crs` returns projections on WGS 84. PROJ's `cea`, `laea`, `aea`, `eqearth` and `sinu` are equal-area on the ellipsoid, so no separate conversion to the authalic sphere is needed. This differs from the plan's default (authalic sphere) and from the plan's names (`to_sphere`, `spherical_area`).

For the later sphere solver this does not close a door: ellipsoidal cylindrical equal-area differs from the authalic-sphere one by a constant scale of about 0.1 % in x and y with the same area.

PROJ computes `moll` and `eck4` on a sphere even for WGS 84 data.

| World, 177 countries, round trip through to_lonlat | mean error % | max error % |
|---|---|---|
| sphere, cea | 0.0007 | 0.009 |
| sphere, moll | 0.0005 | 0.011 |
| sphere, eck4 | 0.0004 | 0.008 |
| sphere, eqearth | 0.0004 | 0.008 |
| WGS 84, cea | 0.0007 | 0.009 |
| WGS 84, eqearth | 0.0004 | 0.009 |
| WGS 84, moll or eck4 | 0.40 | 0.67 |

Plan acceptance (sphere; cea, moll, eck4): max 0.22 %, mean 0.009 %. Met.

## Warning threshold

| Input | variation of true / planar area |
|---|---|
| US states, Albers (5070); Europe, 3035; world, cea | 0.0 % |
| Netherlands, 28992 | 0.04 % |
| WGS 84 world, moll | 1.3 % (no warning) |
| US states, LCC (ESRI:102004) | 54 % |
| world, Robinson | 208 % |
| Europe without Russia, France, Norway, Web Mercator | 456 % |
| US states, Web Mercator | 765 % |

## For you to judge

- The 2 % threshold of the new warning. Users who run Web Mercator data will now see a warning.
- The API names, and that `is_equal_area(crs)` from the plan is replaced by `area_distortion(data)`, which measures over the extent of the data: a conformal projection of a city is not flagged.

## Verification

2299 passed, 2 skipped, 4 xfailed after the rebase onto main @ 6ad12c0; mypy, deptry and pre-commit are clean. `pyproj`, already installed through geopandas, is now listed as a dependency.

## Update 2026-12-10: merge blockers

Main (with PR 240) is merged into the branch through the stack below it. The full test suite passes on all nine sphere branches merged together (2539 passed, 2 skipped, 4 xfailed).
