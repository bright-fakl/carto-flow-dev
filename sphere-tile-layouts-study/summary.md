---
title: Tile layouts on the sphere (feasibility study)
description: Candidate sphere grids for layout="tiles" with projection="sphere", a prototype on an icosahedral hexagon grid with one tile per region, tile_count and group_by, a comparison with the equal-area projection used today, and a split into pull requests.
kind: exploration
topic: symbol
project: carto-flow
date: 2026-12-20
---

Issue 311.

## Recommendation

- Use one grid family: the icosahedral hexagon grid (Goldberg polyhedron) with indices (m, n), 10 (m² + mn + n²) + 2 tiles, 12 of them pentagons. It has the finest control over the tile count of the families compared, adds no dependency, and reuses the assignment solver of the planar tile layout.
- Support one tiling on the sphere, the hexagon. Every other `tiling` is rejected there.
- Implement it as a second lattice behind one solver, not as a second solver.
- The main gain over today's Equal Earth result is the shape of the tiles on the earth at high latitudes and no cut at longitude 180. The gain in layout metrics is small.

![](world_globe.png)

Input, planar tiles (Equal Earth) and sphere tiles seen from three directions. Planar hexagons are stretched at high latitudes; sphere tiles are not.

## What a sphere tile layout should produce

The same as the planar one, in longitude and latitude (EPSG:4326):

- One tile per region, or `tile_count` tiles per region, or one connected block per `group_by` group.
- `tiles_gdf` with the used tiles and `regions_gdf` with their union per region or group.
- One symbol per tile. Each tile has its own shape (about 1.0 to 1.6 ratio of longest to shortest edge), so the symbol is built in the equal-area projection centered on the tile. This is the per-tile symbol mechanism that tilegram import already uses.
- `tile_scale` with its present meaning: a tile has `tile_scale` times the mean needed area. The grid is the smallest one with at least `4πR² / tile area` tiles, and at least as many as are needed.

## Candidate grids

Computed here (areas relative to the mean; edge ratio is longest over shortest edge of a tile, on great-circle chords):

| grid | tiles | area min to max | edge ratio median / max | neighbors |
|---|---|---|---|---|
| hexagon grid (6,3), unrelaxed | 632 | 0.60 to 1.19 | 1.12 / 1.42 | 6; 5 at 12 pentagons |
| hexagon grid (6,3), Lloyd relaxed | 632 | 0.83 to 1.03 | 1.39 / 1.63 | same |
| hexagon grid (6,3), weighted cells | 632 | 1.00 to 1.00 | 1.55 / 1.83 | same |
| cube sphere, gnomonic | 600 | 0.45 to 1.84 | 1.15 / 1.40 | 4; 3 corners meet at 8 points |
| cube sphere, equiangular | 600 | 0.90 to 1.17 | 1.15 / 1.41 | same |
| HEALPix, nside 4 (chord approximation) | 192 | equal by construction | 1.02 / 1.60 | 4 edge neighbors; 3 pixels meet at 8 points |

Tile counts and the largest step from one available count to the next:

| family | counts | 100 to 300 tiles | 300 to 1000 | 1000 to 6000 |
|---|---|---|---|---|
| hexagon grid, all (m, n) | 10 T + 2 | 33 % | 16 % | 5 % |
| hexagon grid, mirror-symmetric only (n = 0 or m) | 10 T + 2 | 56 % | 33 % | 23 % |
| cube sphere | 6 k² | 56 % | 31 % | 17 % |
| HEALPix | 12 nside² | 125 % | 56 % | 23 % |
| H3 (by resolution) | 122, 842, 5882, 41162 | one level | about 600 % | about 600 % |

Other points:

- **H3.** Fixed resolutions with a factor of about 7 between them do not meet the requirement that the tile size be controllable. Hexagon areas differ by a factor of up to about 2 at fine resolutions (values from the H3 cell statistics page). Adds a compiled dependency.
- **Snyder equal-area icosahedral grid (ISEA).** Exactly equal hexagons and the same counts, by construction. It needs its own forward and inverse projection, or an external package. Not implemented or measured here.
- **HEALPix and cube sphere.** Square-like tiles with 4 edge neighbors, coarser counts. HEALPix pixels are rhombi whose orientation changes over the sphere.
- **A planar lattice in a local projection.** An equal-area azimuthal projection covers data around one center, which `projection="auto"` already does up to 80 degrees. It is not a solution for data covering much of the earth.

"Weighted cells" is a cell of the form `{x : x·v_i >= x·v_j}` with `v_i = w_i p_i`. It is the dual of the convex hull of the `v_i`, has great-circle edges, and the weights `w_i` are iterated until all areas are equal:

```python
for it in range(200):
    cells, neighbors = power_cells(p * s[:, None])          # hull of the weighted centers
    areas, centroids = cell_moments(p, cells)
    if np.abs(areas / target - 1).max() < 1e-6:
        break
    s *= 1 + 0.12 * (target - areas) / target * step**2     # larger weight, larger cell
    if it < 100:
        p = normalize(centroids)                            # Lloyd move
```

It took 14 to 32 s for 632 to 1002 tiles (Python loops, not optimized), against under 1 s for Lloyd relaxation alone. On the world data it gives the same layout quality (neighbor pairs kept 75.5 % against 76.1 %).

## Prototype

Grid with Lloyd relaxation, then:

- One tile per region: the planar linear assignment and annealing, with great-circle distances and tile and region directions as chords of unit vectors.
- `tile_count` and `group_by`: the planar optimal transport (`solve_transport`), `swap_search` and `chain_search` unchanged, because they work on a cost matrix and a neighbor graph. Three planar parts were replaced: the silhouette allocation (tiles ordered by signed great-circle distance to the land part), the convex-hull cost of an unused tile (depth inside the land), and the matching of group members (in the tangent plane at the middle of the group).

```python
# cost of tile t for unit u: squared distance in tile steps to the geometry and to the centroid
cost[u] = (distance_to_shape(centers, geoms[u]) / step) ** 2 + 0.1 * (angle(centers, middle[u]) / step) ** 2
label[allowed] = solve_transport(cost[:, allowed], capacity, unused_tile_cost)
label = chain_search(swap_search(label, cost, reserve, neighbors), cost, reserve, neighbors, depth=8)
```

## Comparison with today's result

"Planar" is `create_symbol_cartogram(..., layout="tiles", projection="auto")`: Equal Earth for the world, the Pacific set, group_by and tile_count; Lambert azimuthal for the northern set. All metrics are measured on the earth, against the neighbor pairs of the sphere data. "Kept" is the share of neighbor pairs whose tiles share an edge. "True contacts" is the share of contacts between regions that are neighbors. "Direction" is the mean angle between the tile direction and the region direction of kept pairs. Inputs are the bundled world data and subsets of it, sized by population.

| input | layout | tiles in grid or window | kept | true contacts | direction | mean displacement | edge ratio median / max | seconds |
|---|---|---|---|---|---|---|---|---|
| world, 177 | planar | 565 | 73 % | 61 % | 29° | 1070 km | 1.28 / 2.14 | 4.8 |
| world, 177 | sphere (6,3) | 632 | 76 % | 61 % | 27° | 980 km | 1.39 / 1.63 | 6.3 |
| Pacific rim, 48 | planar | 268 | 91 % | 60 % | 27° | 1350 km | 1.33 / 2.21 | 1.3 |
| Pacific rim, 48 | sphere (5,1) | 312 | 93 % | 58 % | 27° | 1130 km | 1.41 / 1.60 | 2.1 |
| north of 45°, 31 | planar | 179 | 72 % | 63 % | 21° | 1390 km | 1.14 / 1.38 | 0.8 |
| north of 45°, 31 | sphere (6,1) | 432 | 77 % | 70 % | 24° | 1340 km | 1.40 / 1.61 | 1.6 |

Seconds include building the grid, 1.2 to 5.1 s of the sphere runs on their first build; nothing is cached.

![](world.png)

Input, planar and sphere results for the world, in longitude and latitude.
![](pacific.png)

Pacific rim, centered on longitude 180. The planar result is cut there, with the two sides at opposite edges of its map.
![](north.png)

Regions north of 45°, seen from the pole. "auto" computes this set in a local projection already; the sphere result is comparable and not better in shape.

Variation between runs: with 5 orientations of the grid the sphere layout kept 76 to 78 % of the world's neighbor pairs (direction 27° to 29°, displacement 980 to 1060 km); the planar layout with rotations of 0, 15, 30 and 45 degrees kept 71 to 73 %. Differences of a few percent on the other two sets are within what one change of orientation can produce.

### group_by and tile_count

World without Antarctica.

| case | layout | kept | split groups | correct tile counts | mean displacement |
|---|---|---|---|---|---|
| group_by continent | planar | 55 % | 2 of 6 | | 1790 km |
| group_by continent | sphere (7,2) | 60 % | 0 of 6 | | 1980 km |
| tile_count (population / 40 million, at least 1) | planar | | | 175 of 175 | 1170 km |
| tile_count | sphere (10,1) | | | 175 of 175 | 1180 km |

![](group_by.png)

group_by continent: input, planar, sphere.
![](tile_count.png)

tile_count: input, planar, sphere.

The sphere allocation of this prototype is simpler than the planar one (no `components`, no pocket closing, no far pieces of a region).

## Grid orientation and pentagons

A pentagon has 5 neighbors. With the icosahedron's vertices at the poles, 2 of the 12 pentagon centers are over land of the world data. Over 3000 random 3D orientations the median is 3 and the best is 0, reached by 0.4 % of them; the search takes 1 s. Choosing the orientation from the data puts the pentagons over water where possible, at the cost of a grid that differs between inputs.

## How the existing options carry over

| option or feature | on the sphere |
|---|---|
| `tiling` | hexagon only |
| `tile_scale` | same meaning; the count is quantized (table above) |
| `tile_count`, `group_by` | carry over (prototyped) |
| `compactness` | carries over, but the lattice window is the whole sphere, so the same number allows more tiles than in the plane; to be calibrated |
| `components` | "separate" carries over; "connected" and "spaced" need the attach step rewritten with great-circle directions (not prototyped) |
| `rotation` | turns the grid about the polar axis |
| `offset` | no meaning |
| `spacing`, symbol styling, sizing, `size_normalization` | unchanged |
| neighbor pairs, supplied adjacency | from the sphere data, including pairs across longitude 180 |
| point input | a tile per point follows the `tile_count` and `group_by` path. A boundary of the whole earth cannot be filled exactly, because the grid count rarely equals the number of points. Not tried |
| `pre_morph` | the sphere flow morph could supply the positions; not tried |
| coast term | needs a tangent direction per tile; off in the prototype |
| straight-line push move of the annealing | no direction is shared by all tiles; off in the prototype |
| `save` / `load`, `to_globe`, `plot_globe` | work (tried) |
| `plot_tiling`, `to_tilegram` | raise, with messages that do not fit the case |
| landmarks | not tried |

## Longitude and latitude, longitude 180 and the poles

Tiles are built from unit vectors and converted by the existing conversion, which splits at longitude 180 and closes a ring along a pole. Checked on grid (6,3):

- Default orientation and 5 random 3D orientations: no invalid polygon, and the tile areas sum to and cover 100 % of the 360 by 180 degree rectangle.
- A tile corner or edge exactly on a pole: 0.4 % of the rectangle is missing. This is a defect of the shared conversion, not of the grid: `to_lonlat` of a square in polar stereographic (EPSG:3995) with one corner at the pole gives longitudes 0 to 180 instead of 90 to 180. A vertex on a pole has no longitude and has to become two vertices, at the longitudes of its two edges.

Africa moved by 180 degrees, with the grid turned by 180 degrees: the neighbor matrix is identical, one region center moves by 0.5 km (densification at the cut), and 41 of 51 regions get the same tile; the annealing is sensitive to very small changes. With the grid not turned, 88 of 109 pairs are kept against 87.

![](seam.png)

Africa moved across longitude 180: input, planar (local projection) and sphere tiles.

The prototype still finds "near" regions and island groups with planar distances, which do not wrap at longitude 180. This has to become a great-circle query.

## Run time and size (world data, one tile per region)

| tiles | grid | problem setup | solve | outlines |
|---|---|---|---|---|
| 632 | 0.6 s | 0.1 s | 1.6 s | 0.7 s |
| 1002 | 1.1 s | 0.2 s | 2.2 s | 1.1 s |
| 2562 | 3.0 s | 0.3 s | 2.4 s | 2.8 s |
| 4842 | 4.6 s | 0.5 s | 2.4 s | 4.9 s |

Grid and outlines can be cached per (m, n) or limited to the tiles in use. `tile_count` and `group_by` solve a dense assignment over the usable tiles, as in the plane.

## What stays difficult

- **Small areas.** Regions of one country need tens of thousands of tiles on a full grid. `"auto"` uses the plane there; an explicit `"sphere"` needs a clear error or a grid built only near the data.
- **Pentagons** remain: 12 places with 5 neighbors.
- **Unequal tiles.** 0.81 to 1.04 of the mean with Lloyd relaxation. It matters if tile counts are read as areas; exact equality costs shape and time.
- **No canonical tile.** No `TilingResult`, so `plot_tiling` and the tilegram document need their own sphere form (a lattice type with (m, n) and an orientation, or explicit tile outlines), a format version and an editor that can show a globe.
- **Other tilings.** The isohedral tilings of isotile are plane tilings. Some with 6-fold symmetry could be wrapped on the icosahedron with defects at its 12 vertices; this has not been studied.

## Proposed pull requests

Line counts are estimates of source plus tests.

| # | content | size |
|---|---|---|
| 0 | fix a ring with a vertex or edge on a pole in the longitude and latitude conversion (independent) | 80 |
| 1 | solver works on a lattice description: tile centers, neighbors, one normal per tile, costs computed by the lattice. The plane is the case of 3D points with z = 0 and normal (0, 0, 1), so no curved branch is needed. No change of results, shown by bit-identity | 250 |
| 2 | sphere grid and one tile per region: grid module, result, errors for unsupported options, plot_tiling and tilegram messages, great-circle "near" and islands, docs | 900 |
| 3 | `tile_count`, `group_by`, `compactness`, far pieces of a region | 450 |
| 4 | `components`, coast term, orientation | 250 |
| 5 | tilegram document for sphere lattices (with the editor work) | 400 plus editor |

The formulation in PR 1 has not been tried; the prototype uses a flag in the numba kernel.

## Decisions for the user

1. **Grid family.** Hexagon grid only (recommended), or also a square-like grid (cube sphere) later, or an exact equal-area projection (ISEA).
2. **Equal areas.** Lloyd relaxation, 0.83 to 1.03 (recommended for one symbol per tile), or weighted cells, exactly equal but less regular and slower.
3. **`projection="auto"`.** Whether tiles use the sphere above 80 degrees. It changes existing world results, and tilegram export and `plot_tiling` stop working for them. Recommended: only an explicit `"sphere"` until PR 5; this needs a per-layout exception to the `"auto"` rule.
4. **Grid orientation.** Fixed (recommended as default, with an option), or chosen from the data to put pentagons over water.
5. **Where the grid lives.** carto-flow (recommended; about 300 lines, needs only scipy), or isotile as a spherical part of the library.
6. **New option.** A grid resolution `(m, n)` on `TileLayoutOptions`, meaningful only on the sphere, or `tile_scale` only.
7. **Scope of a first release.** PR 2 alone (one tile per region), or PR 2 and 3 together.

## Verified and not verified

Verified: the figures and tables above (one run per cell unless stated); 212 existing tile and sphere symbol tests pass with the solver change of the prototype; `plot_globe`, `save` and `load` on a sphere result.

Not verified: bit-identity of planar results with the change; ISEA; point input, `pre_morph`, landmarks and `components` on the sphere; data with islands on both sides of longitude 180; inputs larger than the world countries.
