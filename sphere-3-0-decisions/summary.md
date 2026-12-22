---
title: "Sphere cartograms in 3.0.0: decisions"
description: Decisions after the review of the sphere PRs; automatic projection, result coordinates, public helpers, Voronoi, large regions, the poles, defects and merge order.
kind: proposal
topic: infra
status: led-to
project: carto-flow
issue: 89
related: sphere-cartograms-study, sphere-helpers-pr, sphere-per-region-pr, sphere-flow-pr, globe-visualization-proposal
date: 2026-12-10 23:50
inputs: review of carto-flow PRs 245, 246, 248 and 252 to 257 (review.md in this folder); decisions made by the user one at a time on 2026-12-10.
closed: 2026-12-22 00:01
---

Where this page differs from earlier pages or review.md, this page counts.

## 1. How a computation is projected

One argument `projection=` on every cartogram type replaces `MorphOptions(domain="sphere")`, `local_equal_area=True`, `layout="sphere"` and `backend=SphereBackend()` as ways to ask for the sphere. Tuning still goes in options and backend objects.

| value | meaning |
|---|---|
| `"auto"` (default) | carto-flow decides |
| `None` | compute on the coordinates as given |
| an equal-area CRS | compute in it |
| `"sphere"` | whole-earth method |

`"auto"`: nothing is done if there is no CRS or the CRS is equal-area over the data (the existing check). Otherwise the smallest cap on the globe that holds the data is found; up to a radius of 80 degrees a centered equal-area projection is used, above that the sphere method. The result records what was used in `result.projection`. Equal-area input is computed exactly as before.

Measured cap radii (bundled data): contiguous US 21, South America 34, Africa 40, North America 50, Asia 58, Europe with Russia and French Guiana 68, Asia and Europe 94, Africa, Europe and Asia 97, world 176 degrees. The mean of the vertices is not a usable center (it gives 86 for Europe).

To test: border mismatches after reprojection, options given as distances (they are in the internal projection's meters), and cartograms near the limit.

## 2. Coordinates of results

- `to_geodataframe`, `to_geojson`, `get_geometry`: the CRS of the input.
- `plot()` and animations: equal-area by default (the input's if it is equal-area, else the computation's; Equal Earth for the whole earth).
- `plot()` and animations also take `projection=`: any CRS, including one that is not equal-area, without a warning; `None` draws raw coordinates. The documentation says that areas in such a view are not proportional.
- `result.projection` replaces the `domain` and `geodesic` flags. The plot function returns the projection of the axes.

## 3. Public helpers

Changed 2026-12-15: `to_lonlat`, `check_geodesic_areas`, `AreaCheck` and `area_distortion` stay public, because the
guide for global data tells users to call them.

Public: `plot_globe`, `to_globe_html`, `equal_area_crs`, `geodesic_area`. Private: the exports of the flow sphere module, `Layout.input_frame`. `globe` and `globe_html` become one module.

## 4. Voronoi on the sphere

Fix before 3.0.0: 0 to 360 longitudes (mean error 32 % against 0.17 %), and the divergence of weighted `boundary="bbox"` with few regions (48 % to 78 %, overlapping cells). If the second cannot be fixed, that combination raises. Open a follow-up issue to bring down the run time (65 s for the world; 427 s with `bbox`).

## 5. Regions larger than a hemisphere

`geodesic_area` returns the correct area. Noncontiguous, partition and dot density raise an error that names the region and suggests splitting it. Test flow, symbols, Voronoi and compaction with such a region: a correct result or a clear error.

## 6. The poles

The sphere flow method must work well for regions around the poles. A study comes before any code change, comparing (a) placing the method's poles where there is no land and (b) a solver without the pole problem, for example spherical harmonics or two overlapping grids.

Test cases: world countries with Antarctica by population; a map of the whole sphere with a region on each pole; a region that has to grow a lot at a pole and one that has to shrink a lot. To pass: polar regions reach their targets about as well as others, shapes do not turn into strips, run time stays comparable. The user decides from a report with figures; the general solver wins if it passes at acceptable cost. The whole-earth flow cartogram holds up 3.0.0.

The wrong velocity in the pole rows (about 68 %) is covered by the study; it needs its own fix only if the current solver is kept.

## 7. Plain defects

- The conversion to longitude and latitude breaks neighbors apart by rounding (Africa: invalid coverage rows 4 to 18): give shared borders identical points.
- The same conversion without splitting drops a hole that surrounds a pole.
- pyproj is called with 1-element arrays (NumPy deprecation).
- Compaction may build `+rf=0` for a spherical datum: test, then fix.
- Move the helpers that compaction, Voronoi and symbols import from the flow module to `geo_utils`.
- Use one earth model: the authalic sphere, with latitudes converted.
- Clearer error for `equal_area_crs(data=world)`; no CRS named `unknown`.
- Each change documents its own limits; correct the outdated statements in the globe guide.

## 8. Order

1. The user reviews and merges #243, #244 and #251.
2. The sphere session fixes only the blockers in the existing PRs: the `_default_view` import that breaks 253 with 254, and the conflicts.
3. The user merges the sphere PRs from #245 up, with a light review.
4. Follow-up PRs, reviewed in full: projection argument, coordinates and plotting; public helpers and plain defects; Voronoi and large regions.
5. The pole study runs alongside, in a separate agent or session.

## Pole study result (2026-12-10)

Chosen: method M2 of [sphere-pole-study](../sphere-pole-study/), a latitude-longitude grid with a finite-volume Laplace-Beltrami solve, a gradient across the pole, vertices moved on the sphere and pole closures rebuilt for each rasterization. No new dependency. It is built after the user has merged the existing sphere PRs, as one follow-up PR (estimate: about 600 lines with tests). The implementation also has to cover: why the equator control needs 115 iterations against 49; holes that wind around a pole; plots, animations, validity repair and `to_geodataframe` with rings around a pole.

## Symbol layouts on the sphere (2026-12-11)

Decided after the [packing study](../sphere-packing-study/):

- The separate `SphereLayout` of PR 255 is not merged. The sphere is a mode of the existing layouts, selected by `projection="sphere"`: packing and centroid.
- Flow-density and tile layouts have no sphere mode. When `projection="auto"` would select the sphere for them, they fall back to an equal-area projection of the whole earth and warn.
- The input preparation, symbol drawing and conversion to longitude and latitude of PR 255 are reused. On the sphere, `compactness` and `expansion` are ignored and `shape="square"` raises.

## Options that the sphere method does not support (2026-12-11)

One rule for all cartogram types, also for layouts without a sphere mode:

- With `projection="auto"`, when the data would select the sphere but the layout has no sphere mode or a given option is not supported there, a flat equal-area projection of the whole earth is used, with a warning that names the cause.
- With an explicit `projection="sphere"`, the same cases raise an error.
- No option is ignored without a message.
