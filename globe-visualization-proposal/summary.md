---
title: "Plan: globe views for every cartogram type"
description: What each cartogram type can do on a sphere today, and a staged plan so that a user can draw any result on a globe with one call. S1 to S5 are implemented in PRs 252 to 257.
kind: proposal
status: led-to
issue: 89
topic: infra
project: carto-flow
date: 2026-12-10 15:00
related: sphere-cartograms-study, sphere-flow-pr, sphere-per-region-pr, plot-globe-pr, globe-html-pr, globe-continent-pr
closed: 2026-12-11 02:18
---

## Goal

A user draws any carto-flow result on a globe with one call, without knowing about projections, the antimeridian or the far side of the globe:

```python
plot_globe(result, column="pop_est", center=(20, 10))   # static figure
to_globe_html(result, "map.html", column="pop_est")     # rotatable globe
```

## What works today

Measured on the branch of PR 248, with the bundled world data (Antarctica removed). "Converts" means that `to_lonlat` returns longitude and latitude for every region.

| type | one continent (equal-area azimuthal) | whole earth |
|---|---|---|
| flow | converts (planar) | `domain="sphere"` (PR 248) |
| noncontiguous, partitions, dot density | `local_equal_area=True` (PR 246) | `local_equal_area=True` |
| Voronoi | converts | converts; longitude 180 is a hard border |
| symbol, centroid layout | converts | fails: 7 symbols end up outside the map |
| symbol, tiles | converts | fails: 7 tiles outside the map |
| compaction | converts | fails: 2 regions outside the map |

Areas after conversion differ from the areas in the plane by less than 0.001 % on a continent (Voronoi on the whole earth: 0.07 %).

So the continent case already computes correctly. What is missing there is drawing. The whole earth has real gaps for symbols and compaction.

Not tested: partitions, dot density and flow on a continent (planar results, expected to convert), other symbol layouts, premorph with `domain="sphere"`.

## Plan

| stage | content | estimate (rough) | PR |
|---|---|---|---|
| S1 | `plot_globe`: one function for every result type and for GeoDataFrames. Converts to longitude and latitude, joins polygons cut at 180 (no seam lines), clips to the visible side, draws an orthographic view with ocean and graticule on matplotlib. Fills follow the existing style system. | 2 to 3 days | A |
| S2 | `to_globe_html`: a rotatable, zoomable globe in one HTML file, with values on hover; shows inline in a notebook. | 2 to 3 days | B |
| S3 | Make the continent case short: `equal_area_crs("laea", data=gdf)` centers itself; one how-to page with an example per type; tests that every type converts and draws. | 1 to 2 days | C |
| S4 | Whole earth for symbols: draw each symbol as a true shape around its center (equal area, not squashed near the poles), and remove overlaps with distances on the sphere, so regions across 180 are neighbors. | 5 to 8 days | D |
| S5 | Whole earth for Voronoi (cells across 180) and compaction. | 5 or more days each | later |

S1 to S3 make every type drawable on a globe, for a continent always and for the whole earth where the table says it converts. S4 closes the symbol gap.

Each PR comes with a report page with figures for you to judge.

## Not proposed

- Tiles on the whole earth: a sphere has no regular tiling of squares or hexagons. It needs a different grid (hexagons with 12 pentagons), which is a new layout.
- A spherical power diagram and spherical compaction from scratch (deferred in the original plan).
- Globe animations. They can follow S2 if wanted.

## Decisions for you

1. **Interactive globe.** Recommended: S2 with d3-geo, loaded by the HTML file from a public CDN. No new Python dependency; the file needs network access to display. Alternatives: bundle d3 into the package (works offline, adds a vendored script), an optional dependency such as plotly or pydeck, or no interactive globe.
2. **Whole earth for symbols (S4).** Recommended: yes, after S1 to S3. Without it, world symbol maps stay planar.
3. **Release.** Recommended: S1 and S3 in 3.0.0; S2, S4 and S5 after it. All of them only add to the API.
