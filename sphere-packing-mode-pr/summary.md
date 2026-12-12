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
after: feat/sphere-mode-symbol-layouts @ dd692d7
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

## Comparison with the flat layouts

Flat and sphere layouts on three regions that an equal-area projection barely distorts, drawn in the same projection,
so that differences come from the algorithm. The control is the flat layout in a second equal-area projection.
Distances are in median symbol diameters (median over symbols). "Touching" is the share of pairs of touching symbols
in the first flat result that also touch in the other result.

| region | layout | sphere vs flat | control: flat vs flat | touching: sphere / control |
|---|---|---|---|---|
| US states | packing, compactness=0 | 0.12 | 0.16 | 75 / 70% |
| US states | packing, default | 0.22 | 0.32 | 66 / 63% |
| US states | dorling() | 0.87 | 1.09 | 20 / 21% |
| US states | centroid | 0.25 | 0.01 | 46 / 93% |
| Africa | packing, compactness=0 | 0.20 | 0.14 | 64 / 58% |
| Africa | packing, default | 0.13 | 0.26 | 65 / 55% |
| Africa | dorling() | 1.00 | 1.30 | 18 / 7% |
| Africa | centroid | 0.03 | 0.12 | 94 / 62% |
| South America | packing, compactness=0 | 0.04 | 0.04 | 83 / 82% |
| South America | packing, default | 0.03 | 0.04 | 77 / 67% |
| South America | dorling() | 0.63 | 0.81 | 47 / 27% |
| South America | centroid | 0.01 | 0.02 | 83 / 83% |

Except for the centroid layout on US states, the sphere result is as close to the flat result as two flat projections
are to each other.

That exception comes from the flat layout itself. The centroids of Maryland and the District of Columbia are 26 km
apart, and the whole arrangement depends on how the two symbols separate.

| test (flat centroid layout, US states) | change of the result, median / largest |
|---|---|
| every start moved at random by 100 m | 0.00 / 0.00 |
| every start moved at random by 1 km (3 seeds) | 0.14 to 0.17 / 0.85 |
| only Maryland moved by 1 km | 0.14 |
| any one other state but DC moved by 1 km | below 0.04 (New Jersey, West Virginia and 45 more: below 0.01) |

Without the District of Columbia, sphere against flat is 0.031 and flat against flat (second projection) 0.031. The
sphere solver itself matches the flat one: on the flat problem shrunk to a small patch of the sphere the results are the
same. At the size of the US the curvature differs enough to separate the pair differently.

figure: fig_compare_1.png — Africa: flat, sphere, and both outlines.
figure: fig_compare_0.png — US states.
figure: fig_compare_2.png — South America.

## Start points, compactness and expansion

A symbol starts at the centroid of its region, taken in the equal-area projection centered on the region.

`compactness` pulls along the great circle toward the area-weighted mean direction of the symbols. `expansion`
multiplies the arc of every symbol from that direction. Without a mean direction (symbols surround the sphere),
`compactness` has no effect; without a hemisphere that holds all symbols, `expansion` has none. Both warn. Flat results
are unchanged.

On the world (177 symbols) the expansion is skipped. A global center was tried there: it moves symbols by up to 80
degrees in that step, most of them return, and nothing improves. One center per cluster of overlapping symbols ended
farther from the starts (packing, compactness=0: median 20 degrees against 5.5) and was not used.

## Behavior of options

Every option of `PackingLayout` and `CentroidLayout` and every argument of the two functions was checked.

| option or argument | with `projection="sphere"` |
|---|---|
| `compactness` (`PackingLayout`) | pull toward the weighted mean direction; warns and has no effect if the mean has no direction |
| `expansion` | scales the arcs from the mean direction; warns and has no effect if the symbols do not lie within a hemisphere |
| `save_history` with the centroid layout | `ValueError` (that layout records no history, flat or sphere) |
| `shape="square"`, `pre_scale`, tile and flow density layouts | `ValueError` |
| input without a coordinate system | `ValueError` |
| a symbol that covers more than a hemisphere | `ValueError` |
| symbols that cannot be separated | `UserWarning`, status not converged |
| `adjacency_mode` | honored also across longitude 180 |
| `distance_tolerance` | in meters; applies across longitude 180 |
| `topology_gate_distance` | in radians (plane units in the plane) |
| all other options and arguments | used |

## Checks

- Test suite: 2728 passed, 2 skipped, 4 xfailed. `mypy src` and pre-commit pass.
- Flat results are identical to main (compared by hash) in 20 cases, and unchanged by the last commit in 10 cases. Flow density differs by at most 4e-16, which is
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
- `dorling()` on the whole world pulls the symbols into one crowded cap and does not converge in 500 iterations.
