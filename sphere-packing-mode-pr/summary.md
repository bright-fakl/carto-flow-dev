---
pr: 266
kind: pr
title: "Sphere mode for the packing and centroid symbol layouts"
description: projection="sphere" places symbols on the whole earth with the existing packing and centroid layouts. Flat results are unchanged.
url: https://github.com/bright-fakl/carto-flow/pull/266
topic: symbol
project: carto-flow
issue: 89
branch: feat/sphere-mode-symbol-layouts
base: main
related: sphere-packing-study, sphere-3-0-decisions, sphere-symbols-pr
date: 2026-12-11 12:00
before: origin/main @ d04caec (flat computation in Equal Earth)
after: feat/sphere-mode-symbol-layouts @ bab5847
inputs: Natural Earth world countries (177 regions, population), bundled.
---

## What changes

`create_symbol_cartogram` and `create_layout` take `projection=`, with the values None (default) and `"sphere"`.
`"sphere"` works with `PackingLayout` and `CentroidLayout`:

- the layout data is prepared in a cylindrical equal-area plane of the earth;
- neighbors across longitude 180 are added;
- the layout places the symbols as unit vectors with great-circle distances;
- each symbol is drawn in the equal-area projection centered on it and converted to longitude and latitude.

Input preparation, drawing and conversion come from PR 255. Its `SphereLayout` and placement algorithm are not used.

## Figures

figure: fig_before_after.png — Packing layout. Top: flat computation in Equal Earth, as on main (2 of 177 symbols lie outside the map and are not drawn). Bottom: projection="sphere".
figure: fig_centroid.png — Centroid layout. Top: flat (1 symbol outside the map). Bottom: projection="sphere".
figure: fig_plot.png — plot() of the sphere results: longitude and latitude drawn as plane coordinates.

## Behavior of options

| option | with `projection="sphere"` |
|---|---|
| `compactness`, `expansion` (`PackingLayout`) | no effect, no message (both have non-zero defaults); documented |
| `shape="square"`, `pre_scale`, tile and flow density layouts | `ValueError` |
| input without a coordinate system | `ValueError` |
| a symbol that covers more than a hemisphere | `ValueError` |
| symbols that cannot be separated (they cover most of the sphere) | `UserWarning`, status not converged |
| `distance_tolerance` | in meters |

With `compactness` without effect, the `PackingLayout.dorling()` preset only removes overlaps.

## Checks

- Test suite: 2717 passed, 2 skipped, 4 xfailed. `mypy src` and pre-commit pass.
- Flat results are identical to main (compared by hash) in 28 cases. Flow density differs by at most 4e-16, which is
  also the difference between two runs of main.
- Sphere: `group_by`, `tile_count` (460 symbols), regions on both poles and across longitude 180, zero and missing
  values, point polygons, history, restyling, plots, `to_geodataframe`, `to_geojson`, `save`/`load`, globe views.
- `plot()` failed on a symbol split at longitude 180; it now draws every part.

## Run time

World countries (177 symbols): packing 6 s, centroid 7 s. With `tile_count` (460 symbols): packing 37 s,
centroid 55 s. Measured once, on a busy machine.

## Limits

- Results are in longitude and latitude (WGS 84), also for input in a projection.
- `plot()` draws longitude and latitude as plane coordinates.
- With a group force, `group_by` pulls the parts of a group together across the sphere; a group that spans the
  globe moves its symbols far from their regions.
