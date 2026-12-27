---
title: "Rectangles on the sphere: oriented boxes in the frame of each pair"
description: Prototype of squares and rectangles on the sphere in the centroid and packing layouts, with a separating-axis test; measurements, size estimate and alternatives for issue 365.
kind: exploration
url: https://github.com/bright-fakl/carto-flow/issues/365
topic: symbol
project: carto-flow
date: 2026-12-22
related: sphere-boxes-pr
status: led-to
closed: 2026-12-26 23:27
---

# Rectangles on the sphere: oriented boxes in the frame of each pair

Prototype on a copy of the main branch (after PR 400), outside the library. No library change.

## Result

- Oriented boxes work in both layouts. At the default spacing the drawn symbols have 0 overlapping pairs on US states, Europe and the synthetic cases, and 1 or 2 pairs of about 1 % of the smaller symbol on the world (177 regions).
- Push and contact steps of the packing layout work with tilted boxes. What breaks is the bookkeeping around them (listed below).
- Quality is close to the planar rectangle layouts. Against circles on the sphere, boxes keep neighbor directions better in some cases and worse in others.
- Run time is 2 to 8 times that of circles on the sphere in this unoptimized NumPy prototype.
- `aspect="geometry"` needs a fix on the sphere: today the ratio would come from the cylindrical equal-area plane, where high-latitude regions are strongly stretched.
- The small alternative (`projection="auto"` keeps box shapes on a plane) does not work as is for world data in longitude and latitude.

Today `shape="square"` and `shape="rectangle"` raise with `projection="sphere"`, and with `projection="auto"` on the world data set (verified for both).

## Method

Each symbol is drawn north-up in the equal-area projection centered on it, so two symbols have different axes. For a pair, the great circle from the first center to the second is the x axis, and the angle of each symbol's east direction against that circle gives its tilt in this frame. This is a flat picture of two tilted boxes whose centers are the arc length apart. The separating-axis test uses the four face normals: the boxes are separate if on one of them the center offset is at least the sum of the two half-widths seen from that normal, plus the spacing. The existing push rules carry over: `"axis"` picks the normal with the largest offset relative to that sum, `"axis_min"` the one with the smallest penetration, and the push direction is that normal as a tangent vector of the sphere. The planar box layout is the special case with no tilt.

The model is an approximation: edges of a drawn box are not exactly straight in the frame of a pair.

Overlaps, touching pairs and directions were measured on the drawn polygons, not on the solver's model. For sphere results each pair was projected to the equal-area projection centered between the two symbols. An overlap is an intersection above 0.5 % of the smaller symbol; a touching pair is a pair of neighboring regions whose symbols are closer than 15 % of the mean half-side; the direction error is the change of the great-circle bearing between neighbors; wrong direction is the share of pairs with a change above 45 degrees; displacement is in mean symbol sides. One run per case.

## World countries, size by population

![World, squares: input, circles on the sphere, squares on the sphere, squares on the Equal Earth plane](world_squares.png)

![World, rectangles: ratio 1.6, per-region ratio, and ratio 1.6 on the Equal Earth plane](world_rectangles.png)

| Layout, symbols | overlaps | touching | direction error | wrong direction | displacement | time (s) |
| --- | --- | --- | --- | --- | --- | --- |
| centroid, circles, sphere | 0 | 0.44 | 26.7 | 0.20 | 0.60 | 8 |
| centroid, squares, sphere | 1 | 0.43 | 21.6 | 0.13 | 0.88 | 18 |
| centroid, squares, plane | 0 | 0.45 | 21.0 | 0.13 | 1.10 | 5 |
| centroid, ratio 1.6, sphere | 1 | 0.43 | 23.4 | 0.15 | 0.91 | 15 |
| centroid, ratio 1.6, plane | 0 | 0.41 | 23.6 | 0.14 | 1.45 | 5 |
| centroid, per-region ratio, sphere | 1 | 0.42 | 21.8 | 0.13 | 0.84 | 16 |
| packing, circles, sphere | 0 | 0.51 | 17.2 | 0.07 | 2.28 | 8 |
| packing, squares, sphere | 2 | 0.47 | 22.0 | 0.10 | 2.32 | 36 |
| packing, squares, plane | 0 | 0.52 | 18.7 | 0.09 | 2.31 | 6 |
| packing, ratio 1.6, sphere | 1 | 0.47 | 25.6 | 0.14 | 2.13 | 59 |
| packing, ratio 1.6, plane | 0 | 0.49 | 20.5 | 0.11 | 2.16 | 7 |
| packing, per-region ratio, sphere | 1 | 0.44 | 25.9 | 0.15 | 2.41 | 49 |

Direction errors in this table are bearings on the globe, also for the planar rows. Measured in the plane of the map the planar errors are 1 to 2 degrees smaller. The planar layouts were computed on input already projected to Equal Earth.

With `spacing=0`, squares on the sphere leave thin overlaps in 17 (centroid) and 12 (packing) pairs, the largest 7 % of the smaller symbol; planar squares and circles on the sphere leave none. In the centroid run the solver's own test found no pair deeper than 1 % of the smaller half-side, so the slivers come from the difference between the model and the drawing: the frame approximation, and the drawing on the ellipsoid while the solver uses a sphere. The two shares were not separated. The default spacing hides most of it. The largest symbols here are about 5000 km wide.

## On the globe

![World, rectangles with ratio 1.6 from the packing layout on three views of the globe, with the input above](globe.png)

Small and medium symbols read as north-up rectangles. The very large ones have visibly curved sides. Near the pole the rectangles turn with the longitude.

Overlap removal does not take the curvature into account. The separating-axis test is a flat approximation per pair: straight sides, in a frame along the great circle between the two centers. The overlap counts on this page are measured on the drawn shapes (vertices at most 25 km apart before conversion to longitude and latitude), so they include the error of this approximation, as far as it exceeds the 0.5 % threshold. Higher coverage of the sphere, where more symbols are large and in contact, was not measured.

## Regional data

![US states: squares and per-region ratios, on the sphere and on a plane](us.png)

![Europe without Russia: squares and per-region ratios, on the sphere and on a plane](europe.png)

No case on the sphere has an overlap. `auto` computes this data on a plane, so this matters only for an explicit `projection="sphere"`.

| Layout, symbols | direction error, sphere / plane | touching, sphere / plane | time (s), sphere / plane |
| --- | --- | --- | --- |
| US, centroid, squares | 19.3 / 17.1 | 0.45 / 0.46 | 6 / 1 |
| US, centroid, per-region ratio | 16.7 / 13.8 | 0.45 / 0.43 | 6 / 1 |
| US, packing, squares | 15.8 / 14.6 | 0.52 / 0.51 | 8 / 1 |
| US, packing, per-region ratio | 13.1 / 12.9 | 0.51 / 0.45 | 7 / 1 |
| Europe, centroid, squares | 12.2 / 11.9 | 0.51 / 0.59 | 4 / 0.4 |
| Europe, centroid, per-region ratio | 10.6 / 11.1 | 0.63 / 0.59 | 4 / 0.4 |
| Europe, packing, squares | 10.7 / 11.2 | 0.61 / 0.60 | 3 / 0.4 |
| Europe, packing, per-region ratio | 10.2 / 9.8 | 0.61 / 0.59 | 3 / 0.3 |

North-up boxes on the sphere look tilted in a flat map with one center (by the convergence of the meridians), most visibly on the US east and west coasts. The planar layouts are aligned with the map.

The push rules `"axis_min"` and `"line"` also gave no overlaps on US states and Europe (ratio 1.6, both layouts), and ratios of 0.25 and 5 gave none on Europe with packing.

## Pole and longitude 180

![A cap of regions around the north pole](pole.png)

![A block of regions across longitude 180](lon180.png)

Synthetic regions with equal sizes. No overlaps, and all box runs converged. The results across longitude 180 match the same block at longitude 0. Around the pole, north-up means toward the pole, so the boxes turn with the longitude, and a symbol close to the pole can have any orientation relative to its neighbor. This is correct for the drawing rule but looks irregular. A symbol whose center is exactly on the pole was not tested.

## What breaks, and what the prototype changed

| Place | Problem | Change |
| --- | --- | --- |
| Sphere checks, pair geometry | Box shapes raise | Remove the three checks |
| Pair geometry | A summed reach is not enough: the test needs both symbols' extents and their positions | Keep both extents; pass the position of the first symbol to about 10 call sites in the packing simulator and 4 in the centroid placement |
| Overlap count on the sphere | Based on circles of the same area: reports 96 to 148 false overlapping pairs on the world results, which would warn and set `converged=False` | Count with the separating-axis test |
| Centroid layout, last pass on the sphere | Does not pass `shape`, `aspect` and `push_rule`, so boxes would be separated as circles | Pass them |
| Coincident centers | A random direction is snapped to a map axis | Keep the random direction |
| Topology, neighbor and contact forces | None | Contact uses the normal of the test |

`plot`, `save`, loading and GeoJSON export of a sphere rectangle result ran without changes. Not tested: `group_by`, `collapse_group`, `tile_count`, point input, the globe HTML export.

## Ratios from the geometry

The layout data of the sphere is prepared in the cylindrical equal-area plane, and `aspect="geometry"`, `"bbox"` and `"moments"` would read the regions there. For 64 of 177 countries the `"geometry"` ratio then differs by more than a factor of 1.5 from the ratio in the region's own projection: Antarctica 60 against 1.1, Greenland 8.3 against 0.54, Russia 8.3 against 1.7, Norway 4.7 against 0.73. The "per-region ratio" rows above use the region's own projection.

![The ratio from the sphere input plane against the ratio from each region's own projection](aspect_source.png)

## Run time

Most of the extra time is call overhead: the sequential separation pass evaluates one pair per call, and the test has four axes per pair. The prototype skips the test for pairs farther apart than their circumcircles when all pairs are evaluated on large inputs. A compiled or scalar path for single pairs should reduce the time considerably; this was not measured.

## Size estimate

The prototype is about 85 changed lines plus a new module of about 70 lines. An estimate for one PR:

| Part | Files | Lines |
| --- | --- | --- |
| Oriented pair test | new module in `layouts/` | 90 to 120 |
| Pair geometry, packing simulator, centroid placement | 4 | 90 to 130 |
| Sphere checks, overlap count, ratios from the geometry | `_sphere.py`, `base.py`, `data_prep.py` | 50 to 70 |
| Faster single-pair path (optional) | new module | 40 to 80 |
| Source total | 7 or 8 | 270 to 400 |
| Tests | 2 or 3 | 150 to 220 |
| Docstrings, docs, changelog | several | 40 to 60 |

Risks: run time of packing on large inputs; the frame approximation for very large symbols; calls of the pair geometry that are easy to miss when positions have to be passed along (passing pair indices would be a cleaner interface than in the prototype).

## Alternatives

1. **Keep raising.** No code. The current message suggests passing an equal-area coordinate system; for world data in longitude and latitude, sized by population, that raises a second error (below). The message could be corrected.
2. **`projection="auto"` keeps box shapes on a plane.** The switch is a few lines, but results are converted back to the input coordinates, and the layout pushes some symbols outside the outline of the map. With `projection="EPSG:8857"` on the current main branch all six combinations of centroid and packing with circles, squares and rectangles (1.6) raised ("vertices outside the area that the projection covers"), with 1 to 5 rows affected. It works for input already in a projected system, or with `size_normalization="max"`, which makes the symbols much smaller (about 3 % of the region area in total instead of 100 %). Making the alternative work needs a second decision, for example returning these results in Equal Earth coordinates. What the planar layout itself looks like is in the right column of the first two figures.
3. **`projection=None`.** Runs for squares on the world data, computing on longitude and latitude as plane coordinates, which distorts areas and distances.

## Recommendation

Implement the oriented boxes, in one PR that includes the ratios from each region's own projection. It is the only option that gives boxes of the right size for world data in the input coordinates without changing what a result contains, and the pair test is a contained addition.

## Open choices

1. Implement the oriented boxes, keep the error, or fall back to a plane.
2. For 3.0.0 or later.
3. Ratios from the geometry on the sphere: the region's own projection (recommended) or raise for the three names.
4. Run time: merge the NumPy version first (recommended) or add the faster single-pair path in the same PR.
