---
title: Tiles on the sphere with an icosahedral hexagon grid (prototype)
description: Prototype of layout="tiles" with projection="sphere" on a Goldberg-polyhedron hexagon grid (12 pentagons), Lloyd-equalized, assigned with the planar Hungarian plus annealing solver; figures for the world, Africa and Europe, and an assessment of the integration.
issue: 89
related: sphere-tile-layouts-study, sphere-tiles
kind: exploration
topic: symbol
project: carto-flow
branch: proto/sphere-hex-grid
base: feat/projection-symbols
date: 2026-12-11 14:00
after: proto/sphere-hex-grid @ e0aaf22
inputs: world, Africa and Europe of load_world(), pop_est
status: led-to
closed: 2026-12-22 00:01
---

figure: grid_areas.png — Grid (6, 3), 632 tiles: tile area relative to the mean, before and after Lloyd relaxation.
figure: world_lonlat.png — World: planar tiles layout (Equal Earth, left) and tiles on the sphere in longitude and latitude (right).
figure: africa_lonlat.png — Africa: planar tiles layout (Lambert azimuthal, left) and tiles on the sphere (right).
figure: europe_lonlat.png — Europe: planar tiles layout (Lambert azimuthal, left) and tiles on the sphere (right).
figure: world_symbols_lonlat.png — World: symbols sized by pop_est, one per tile, in longitude and latitude.
figure: africa_symbols_lonlat.png — Africa: symbols sized by pop_est.
figure: europe_symbols_lonlat.png — Europe: symbols sized by pop_est.
figure: world_globe.png — World: the used tiles on a globe, colored by region index.
figure: africa_globe.png — Africa: the used tiles on a globe.
figure: europe_globe.png — Europe: the used tiles on a globe.

## What the prototype does

Branch `proto/sphere-hex-grid` (commit e0aaf22, on top of `feat/projection-symbols`); no pull request.
`create_symbol_cartogram(gdf, column, layout="tiles", projection="sphere")` places one tile per region on an icosahedral hexagon grid and draws every tile in its own equal-area projection. With `projection="auto"`, data that covers more than 80 degrees uses it too. All of it is in `layouts/tiles/_sphere_grid.py`; 3 other files change by a few lines (see "Changes to existing code").

- **Grid.** `build_grid(m, n)` gives the dual of the geodesic subdivision of the icosahedron with edge vector (m, n): `10 (m^2 + m n + n^2) + 2` tiles, 12 pentagons and the rest hexagons. Centers are the lattice points of the 20 faces, mapped to the sphere; a tile is the spherical Voronoi cell of its center, taken from the convex hull of the centers (circumcenters are the tile corners; Delaunay edges are the adjacency). The icosahedron has a vertex on each pole, so the polar tiles are pentagons. Chiral grids (m != n, n != 0) work the same way.
- **Equalizing.** Lloyd relaxation on the sphere (area-weighted centroids, 100 iterations, vectorized over Delaunay edges). It converges for every grid tried (std of the area 0.035 to 0.054 of the mean, minimum 0.81 to 0.92 of the mean, maximum 1.02 to 1.05), 0.1 to 0.9 s for up to 1000 tiles.
- **Grid choice.** `TileLayoutOptions.tile_scale` keeps its meaning: a tile has `tile_scale` times the mean region area, so the grid needs `sphere area / (tile_scale * mean region area)` tiles, at least one per region; the smallest grid with at least that many tiles is used (at most 6000). A new option `resolution=(m, n)` sets the grid. `rotation` turns the grid about the polar axis.
- **Drawing.** Each tile is a polygon in meters in the projection centered on it, used as a per-tile symbol (`TileLayoutResult.tile_symbols`, the mechanism of tilegram import); `to_globe` converts it to longitude and latitude, split at 180 and closed along a pole. The tiles' own polygons in `tiles_gdf` and `regions_gdf` are made the same way. The union of all tile polygons in longitude and latitude fills the 360 x 180 rectangle (tested to 1 %).
- **Assignment.** The solver of the planar tile layout is reused: linear assignment, then 4 seeded annealing runs. What changed: `_Problem` gets a class flag `curved`; `Terms` gets `curved`; the kernel `_lost` handles unit vectors (directions are chords, the region direction is projected on the plane tangent at the middle of the two tiles); `_lattice_terms` returns an empty "straight on" table when curved; `assign_single` is split so that `solve_problem(problem)` can take a prepared problem. The sphere problem is built in `_sphere_grid._problem`: neighbor pairs from `data.adjacency` (already including pairs across longitude 180), cost = squared great-circle distance in tile steps plus the land term (share of sample points of the tile over the land mass of the region), contacts and hops from the plane geometries.

## Evidence (bundled world data)

| input | regions | grid | tiles | neighbor pairs kept, sphere | kept, planar tiles layout | seconds sphere (planar) |
|---|---|---|---|---|---|---|
| world | 177 | (6, 3) | 632 | 235 / 310 (76 %) | 229 / 311 (74 %), Equal Earth, 1063 tiles | 5.1 (2.4) |
| Africa | 51 | (9, 1) | 912 | 87 / 109 (80 %) | 84 / 109 (77 %), Lambert azimuthal, 173 tiles | 2.8 (0.6) |
| Europe | 39 | (9, 1) | 912 | 62 / 78 (79 %) | 56 / 78 (72 %), Lambert azimuthal, 267 tiles | 2.6 (0.5) |

Area spread of the tiles relative to the mean, before and after Lloyd relaxation:

| grid | tiles | before (min / max / std) | after (min / max / std) |
|---|---|---|---|
| (2, 0) | 42 | 0.92 / 1.03 / 0.054 | same |
| (3, 2) | 192 | 0.68 / 1.10 / 0.116 | 0.87 / 1.02 / 0.036 |
| (4, 3) | 372 | 0.62 / 1.15 / 0.123 | 0.85 / 1.02 / 0.036 |
| (6, 3) | 632 | 0.60 / 1.19 / 0.126 | 0.83 / 1.02 / 0.035 |
| (10, 0) | 1002 | 0.64 / 1.18 / 0.126 | 0.81 / 1.03 / 0.037 |

All grids: valence 6 on every tile except 12 of valence 5; the tile areas sum to the sphere area to 1e-9. The pair counts are against the same neighbor list (the sphere adjacency, which adds the pairs across the seam); the planar runs use their own adjacency, 109 / 78 pairs the same, 311 for the world. The numbers are one run each with the fixed seeds; they say that the layout is not worse than the planar one on these inputs, not that it is better: the sphere run has 3 to 5 times more tiles than regions (so more freedom), the planar run has the smaller window by default.

Run time is seconds for the whole `create_symbol_cartogram` call after the numba cache is warm. For Europe: 0.9 s grid construction (Lloyd), 0.1 s problem, 0.4 s annealing, 0.9 s tile outlines in longitude and latitude. The first two are the same every call and can be cached or restricted to the tiles in use.

## Fit with the existing classes

- **`Layout.supports_sphere`.** `TileLayout.supports_sphere = True`. The tile layout supports the sphere only without `tile_count`, `group_by`, `compactness`, `components`, `pre_morph`, `offset`, and with the hexagon tiling. A new hook `Layout.sphere_unsupported(tile_count, group_by)` (default: empty list) names these; `create_layout` appends them to `unsupported` for `resolve_projection`. So with `"auto"` and data larger than 80 degrees the layout falls back to flat Equal Earth with the existing warning ("the sphere method of TileLayout does not support compactness; computing in the Equal Earth projection"), and `"sphere"` raises with the same cause (both tested). Nothing else of the fallback rule changes.
- **`check_sphere_support`.** Unchanged; it only checks the flag and `shape="square"`, which the tile layout does not have.
- **`LayoutData`.** Unchanged. The sphere data of `sphere_data` is enough: unit-vector positions, seam-aware adjacency, plane geometries, sizes in meters.
- **`LayoutResult` / `TileLayoutResult`.** Reused with `projection="sphere"`. Filled as in the planar case, except `tiling_result` (None: there is no `TilingResult` with one canonical tile and per-tile transforms) and `tile_symbols` (one polygon per tile). `plot_tiling` and the tilegram export raise because they need `tiling_result`. `SymbolCartogram.save` and `load` work (tested by hand: the result loads as `TileLayoutResult` with `projection="sphere"`); the loaded result has no tile set, which is also what a file of carto-flow 2 gives. `metrics.neighbors_kept` is attached ad hoc in the prototype; a real PR needs a field on `TileMetrics`.
- **Styling.** Works unchanged: the symbols reach `to_globe` like those of the packing layout; `plot_globe` draws them. A user style with another `symbol` is fitted into the per-tile symbol by the normal fit rule.
- **Existing test changed.** `tests/test_symbol_sphere.py::test_arguments` expected "tiles" to raise on the sphere; it no longer does.

## What does not carry over

- **Isotile tilings.** A sphere has no tilings by one shape under translations. A different sphere tiling would be an own grid per type (the 5 Platonic solids give a few, the geodesic hexagon grids a whole family; the 93 isohedral types do not exist on a sphere). The planar `Tiling` interface (`generate(bounds, tile_size)`, one `canonical_tile` plus per-tile transforms, `tile_size`, `rotation`/`offset` of the lattice) does not describe it; what the solver needs from a tiling is only `centers`, `neighbors`, tile polygons and a step. A `SphereGrid` with exactly these is what the prototype has.
- **Straight-line push moves.** The annealer's push along a straight line needs a direction shared by all tiles; on a sphere there is none (holonomy at the 12 pentagons). The prototype turns the move off; the swap and the turning push remain. Effect not measured separately.
- **Coast term and hole term.** The coast direction is a planar vector; the prototype sets the coast weight to 0. The hole term works (pentagons are never counted as enclosed).
- **Tilegram format.** The document describes a planar lattice (`lattice.shapes`, centers in plane coordinates, a CRS). A sphere grid has no plane coordinates; it needs an own `lattice.type` ("sphere", with `(m, n)` or an explicit list of tiles as unit vectors or longitude and latitude, plus polygons) and a version bump of the format. The editor of the tilegram would need a globe. Out of scope for a first PR; the export raises a clear error.
- **`tile_count` and `group_by`.** The transport-based allocation (`_allocation.py`, `_assignment.py`) is planar in several places (convex hull, window, distances to geometries); not ported.
- **`pre_morph`.** The flow morph on the sphere exists (`SphereBackend`), but the assignment would have to use the morphed positions on the sphere; not done.

## Open design questions

1. **Count semantics.** Today `tile_scale = 1` means tiles cover the input: for the world that is 632 tiles, of which 177 are used and most of the ocean is empty. Users who want "every tile used" (a tiling of the whole earth by regions) need `tile_scale` large or a different rule; with `n` regions and the smallest grid with `>= n` tiles the layout has almost no free tiles and loses the shape of the land. Decide whether the default stays land-covering and whether a "tile the whole earth" mode (`tile_count` with a total) is wanted.
2. **Equal area.** A spread of 0.81 to 1.03 is visible at 1000 tiles only as slightly different tile sizes; symbols are scaled by value anyway. Exact equal areas would need a capacity-constrained relaxation (iterating on the weights of a power diagram); not needed for the symbol use, needed if tiles are the data symbols.
3. **Orientation of the grid.** One vertex of the icosahedron is on each pole, so the poles carry two pentagons. Pentagons are the 12 places where a region has 5 neighbors at most; for a given input a rotation of the whole icosahedron (not only about the polar axis) that puts pentagons over the ocean is better. A cheap search (minimize the land area under pentagons) would help; `rotation` only moves them along a latitude.
4. **Symbol shape.** Per-tile polygons are exact but not regular: pentagons and the corners of the grid look different from hexagons. The alternative (regular hexagons rotated to the local direction) leaves gaps.
5. **Adjacency across the poles.** Seam neighbors come from the existing `_with_seam_neighbors`; pairs across a pole are not looked for (the plane has no seam there); not tested.
6. **Direction term.** Both directions are chords projected on a tangent plane at the middle of the two tiles; regions far apart are compared there instead of at their own position. Fine for neighbors (their centers are close), not tested for very large regions.
7. **Size limits.** The assignment keeps a dense (tiles x tiles) boolean matrix and (regions x tiles) costs; the cap of 6000 tiles is arbitrary (36 MB for the first). Small inputs (a country) need a grid of tens of thousands of tiles at `tile_scale = 1`; use the planar layout there; `"auto"` already does (the cap of 80 degrees).

## Recommendation for the public API

Use `layout="tiles"` with `projection="sphere"` choosing the grid, as the prototype does, and keep the planar `tiling=` option for planar tilings only (any other `tiling` with the sphere is rejected, and `"auto"` falls back to the plane). Reasons: `projection=` is already the switch between plane and sphere for every function, the fallback rule is the one already documented, a sphere tiling has no meaning without the sphere, and `tiling="sphere_hexagon"` would make a valid-looking option invalid with `projection=None` (a second place for the same constraint). Add `resolution=(m, n)` as the only new option (or a plain `grid_resolution`), meaningful only on the sphere and ignored otherwise (or an error, which is easier to explain). A second sphere grid later (for example a quadrilateralized cube) would then be a value of a new `sphere_grid=` option and not a value of `tiling=`.

## Effort for a pull request

About 3 to 4 working days:

1. Promote the changes in `_anneal.py` / `_single.py` into a clean, documented form; show that the planar results are bit-identical (the existing tile tests, 252 tests with the sphere tests, pass; the added branch is not taken for planar input). Measure the effect of dropping the straight push. (0.5 day)
2. Grid: cache by `(m, n)`, compute outlines only for the used tiles, check the chiral grids and `rotation`, orientation search (open question 3). (1 day)
3. Result fields: `TileMetrics` field for kept neighbors, `plot_tiling` and the tilegram export for a sphere result (error text or a real implementation of `plot_tiling` from `tiles_gdf`), serialization test, `tile_count`/`group_by` message. (0.5 day)
4. Coast term on the sphere (tangent direction at the tile), if wanted. (0.5 day)
5. Tests, documentation (globe-views how-to, global-data page, docstrings of `TileLayoutOptions`), changelog, visual-check page. (1 day)

Not included: `tile_count` and `group_by` on the sphere (another 3 to 4 days: transport on the sphere, allocation without a window), a tilegram format version with sphere lattices (2 days plus the editor).
