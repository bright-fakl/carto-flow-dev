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
after: feat/sphere-mode-symbol-layouts @ 1b8a8d6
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

## Compactness on the sphere

In the plane, `compactness` pulls every symbol toward the weighted centroid of the symbols. On the sphere it pulls
along the great circle toward the area-weighted mean direction of the unit vectors of the symbols. The pull is a
tangent vector as long as the arc, so the `linear` and `normalized` force modes use arcs. The origin and group
attraction use the same arc offsets. The flat code path is unchanged.

When the length of the weighted mean is below 0.1, the symbols surround the sphere and the mean has no direction.
`compactness` then has no effect and a `UserWarning` says so.

Africa, packing layout, distance in km of the symbols from the middle of their regions (median / largest) and the
distance of the farthest symbol from the mean of all symbol centers (cloud radius):

| setting | flat median / largest / cloud | sphere median / largest / cloud |
|---|---|---|
| `compactness=0` | 416 / 2240 / 4397 | 621 / 2561 / 4461 |
| default (0.1) | 408 / 2177 / 4188 | 567 / 2221 / 4301 |
| `dorling()` (0.8) | 1761 / 3892 / 3365 | 1794 / 3921 / 3438 |

World (sphere), angle of the symbols from the weighted mean direction, median / largest: `compactness=0` 58 / 134
degrees; default 53 / 133; `dorling()` 18 / 77. `dorling()` does not converge in 500 iterations on the world: the
symbols are pulled into one cap, which is crowded.

figure: fig_compactness_africa.png — Africa, flat in the Lambert azimuthal equal-area projection of Africa (top) and projection="sphere" (bottom), `compactness=0`, default, `dorling()`. Both drawn in the same projection.
figure: fig_compactness_world.png — World, sphere, `compactness=0` (top), default (middle), `dorling()` (bottom), four views.

For Africa the sphere result follows the flat result: the cloud shrinks in the same order and the `dorling()`
result has the same shape. Individual symbols differ because distances are spherical.

## Comparison with the flat layouts

Flat and sphere layouts on three regions that an equal-area projection barely distorts, drawn in the same projection.
Differences there come from the algorithm, not from the shape of the earth. The control is the flat layout computed in
a second equal-area projection.

Distances are in median symbol diameters (median over symbols). "Touching" is the share of pairs of touching symbols
in the first flat result that also touch in the other result.

| region | layout | PR: sphere vs flat | prototype: sphere vs flat | control: flat vs flat | touching: PR / prototype / control |
|---|---|---|---|---|---|
| US states | packing, compactness=0 | 0.20 | 0.12 | 0.16 | 53 / 75 / 70% |
| US states | packing, default | 0.43 | 0.22 | 0.32 | 44 / 66 / 63% |
| US states | dorling() | 1.07 | 0.87 | 1.09 | 10 / 21 / 21% |
| US states | centroid | 0.29 | 0.25 | 0.01 | 34 / 46 / 93% |
| Africa | packing, compactness=0 | 0.40 | 0.20 | 0.14 | 53 / 64 / 58% |
| Africa | packing, default | 0.37 | 0.13 | 0.26 | 49 / 65 / 55% |
| Africa | dorling() | 1.40 | 1.23 | 1.30 | 8 / 14 / 7% |
| Africa | centroid | 0.31 | 0.03 | 0.12 | 56 / 94 / 62% |
| South America | packing, compactness=0 | 0.19 | 0.04 | 0.04 | 64 / 83 / 82% |
| South America | packing, default | 0.23 | 0.03 | 0.04 | 57 / 77 / 67% |
| South America | dorling() | 0.62 | 0.54 | 0.81 | 69 / 57 / 27% |
| South America | centroid | 0.16 | 0.01 | 0.02 | 58 / 83 / 83% |

Two differences between the PR and the flat algorithm explain most of the gap:

- The sphere path skips the global expansion that scales the symbols outward before overlaps are pushed apart.
  `expansion=1` is accepted and has no effect. The prototype scales the arcs from the weighted mean direction.
- A symbol starts at an area-weighted mean of points on the surface of the region parts, not at the centroid of the
  region. The prototype takes the centroid in an equal-area projection centered on the region.

The centroid layout on US states stays different with the prototype; the cause is not found. The `dorling()` layout
differs as much between two flat projections as between flat and sphere. The prototype is not in the PR and its tests
have not been run.

figure: fig_compare_1.png — Africa, PR as it is: flat, sphere, and both outlines.
figure: fig_compare_fix_1.png — Africa, with the prototype.
figure: fig_compare_0.png — US states, PR as it is.
figure: fig_compare_fix_0.png — US states, with the prototype.
figure: fig_compare_2.png — South America, PR as it is.
figure: fig_compare_fix_2.png — South America, with the prototype.

### Start points and the expansion center on the world

A sphere symbol currently starts at a point on the surface of its region (parts weighted by size), not at the centroid.
Distance to the centroid: US states median 24 km, largest 144 km (Idaho); world countries median 36 km, Antarctica
929 km, Russia 752 km.

Expansion on world countries (177 symbols), distance of the placed symbols from their start in degrees:

| layout | no expansion, median / 90th | one global center | one center per overlap cluster |
|---|---|---|---|
| packing, compactness=0 | 5.5 / 18.3 | 5.3 / 17.8 | 20.0 / 35.0 |
| packing, default | 5.8 / 31.9 | 6.2 / 39.7 | 14.5 / 43.8 |
| centroid | 2.1 / 7.4 | 2.4 / 6.9 | 2.2 / 7.7 |

The global center (area-weighted mean, in Central Asia) moves symbols by up to 80 degrees in the expansion step. The
later steps bring most of them back. Expansion gives no benefit on world data. Centers per cluster end farther from
the starts and are also farther from the flat result on Africa.

figure: fig_world_expansion.png — Packing, default, on the world: no expansion, global center, center per cluster.

## Behavior of options

Every option of `PackingLayout` and `CentroidLayout` and every argument of the two functions was checked.

| option or argument | with `projection="sphere"` |
|---|---|
| `compactness` (`PackingLayout`) | pull toward the weighted mean direction; warns and has no effect if the mean has no direction |
| `expansion` | 1 (default) and 0 are accepted and nothing is scaled; other values raise `ValueError` naming `expansion` (the `centroid()` preset sets 0) |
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

- Test suite: 2723 passed, 2 skipped, 4 xfailed. `mypy src` and pre-commit pass.
- Flat results are identical to main (compared by hash) in 20 cases. Flow density differs by at most 4e-16, which is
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
