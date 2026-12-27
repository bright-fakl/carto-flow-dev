---
title: "Sphere lattice in the tilegram format: design"
description: Design for a third tilegram lattice type, "sphere", for tile layouts computed on the sphere, its effect on the other fields, reading and applying, and the switch of projection="auto"; open choices for review.
kind: exploration
url: https://github.com/bright-fakl/carto-flow/issues/311
topic: symbol
project: carto-flow
date: 2026-12-22
related: sphere-tilegram-pr
status: led-to
closed: 2026-12-26 23:27
---

Part of issue 311. Design for review; no library code is changed.

Decided: the format gets a third lattice type, `"sphere"`, in 3.0.0. It holds each tile's center and corners in longitude and latitude and the neighbor pairs. The file holds no flat layout, so a reader chooses and rotates the projection or shows a globe. Edges are great circle arcs. There is no preferred view. After approval it is implemented, and `projection="auto"` then uses the sphere for tiles where it does for other layouts.

## Open choices

| | choice | recommendation |
|---|---|---|
| 1 | Version. The specification says a new lattice type needs a new major version. | Add `sphere` to 1.0 and keep `"1.0"`. The format is not in a release (the last release, 2.0.0, predates it). The rule applies from 3.0.0 on. |
| 2 | How a tile's outline is stored: `corners` (open list), `polygon` (closed ring, as `explicit`), or a shared vertex table with index lists. | `corners`, per tile. The different name tells a reader that this is not a planar GeoJSON ring. A vertex table saves about a third (1.1 MB instead of 1.6 MB at the largest grid) but differs from the other lattice types. |
| 3 | Must the tiles cover the sphere? | No. Any set of tiles is valid, as for `explicit`, so an editor can delete tiles. carto-flow writes the complete grid. |
| 4 | With `"auto"` on the sphere, data that is widely spread but small needs more than the 6000 tiles the grid allows, and raises. | For this case only, fall back to Equal Earth with a warning. Unsupported options (a tiling other than hexagon, `offset`) raise, as for other layouts. The alternative is to raise in both cases and reword the message, which today advises `projection='auto'`. |
| 5 | When to switch `"auto"`. An earlier decision on issue 311 names two conditions: tilegram export and `plot_tiling` on the sphere. | Keep both. `plot_tiling` still raises on the sphere on `main`. |

## Example

Three mutually adjacent tiles of the smallest grid (12 pentagons). The second tile is centered on the north pole.

```json
{
  "format": "tilegram",
  "version": "1.0",
  "crs": "EPSG:4326",
  "lattice": {
    "type": "sphere",
    "tiles": [
      {"center": [0, 26.5651],
       "corners": [[-36, 10.8123], [0, -10.8123], [36, 10.8123], [36, 52.6226], [-36, 52.6226]]},
      {"center": [0, 90],
       "corners": [[-108, 52.6226], [-36, 52.6226], [36, 52.6226], [108, 52.6226], [180, 52.6226]]},
      {"center": [-72, 26.5651],
       "corners": [[-108, 10.8123], [-72, -10.8123], [-36, 10.8123], [-36, 52.6226], [-108, 52.6226]]}
    ],
    "edges": [[0, 1], [0, 2], [1, 2]]
  },
  "regions": [{"id": "a", "tiles": 2}, {"id": "b", "tiles": 1}],
  "relations": [{"a": "a", "b": "b"}],
  "assignment": [[0, "a"], [1, "a"], [2, "b"]]
}
```

This example validates against the current schema extended as below.

## Schema

`lattice` gets a third alternative. `edges` and `corner_edges` are those of `explicit`.

```json
"lonLat": {"type": "array", "minItems": 2, "items": false, "prefixItems": [
  {"type": "number", "minimum": -180, "maximum": 180},
  {"type": "number", "minimum": -90, "maximum": 90}]},
"sphereLattice": {
  "type": "object",
  "required": ["type", "tiles", "edges"],
  "properties": {
    "type": {"const": "sphere"},
    "tiles": {"type": "array", "items": {
      "type": "object",
      "required": ["center", "corners"],
      "properties": {
        "center": {"$ref": "#/$defs/lonLat"},
        "corners": {"type": "array", "minItems": 3, "items": {"$ref": "#/$defs/lonLat"}},
        "id": {"type": "string"}}}},
    "edges": {"$ref": "as in explicit"},
    "corner_edges": {"$ref": "as in explicit"}
  }
}
```

A tile reference is the index in `tiles`, as for `explicit`. The schema's existing `if periodic ... else explicit` rule for `assignment` covers `sphere` unchanged. The indexes identify tiles, so their order is kept, as for `explicit`.

## Conventions

- **Values.** Longitude and latitude in degrees. Writers use longitude in (-180, 180] and write 0 for a point on a pole; readers accept -180 to 180. Longitudes of one tile are not unwrapped or split.
- **Edges.** The great circle arc (shorter than 180 degrees) between consecutive corners on the sphere with these coordinates, including from the last corner to the first. The first corner is not repeated.
- **Winding.** Counterclockwise seen from outside the sphere. Readers accept either direction.
- **Poles and longitude 180.** No special case in the file: a tile may surround a pole or cross longitude 180. carto-flow's grid has a pentagon centered on each pole (with no corner on it); 83 of the 6012 tiles of the largest grid cross longitude 180.
- **Pentagons.** 12 tiles of carto-flow's grid have 5 corners, the others 6. The format allows any number from 3.
- **Corner-only pairs.** carto-flow's grid has none (every corner joins 3 tiles), so it writes no `corner_edges`.
- **Latitude, radius, areas.** carto-flow takes the grid's latitude directly as WGS 84 geodetic latitude; it does not convert it from authalic latitude. Its plane for the region data does use authalic latitude, and `tile_size` is the grid step times the authalic radius (6371007 m). The file needs no radius. Consequence: tiles of equal area on the sphere differ on the ellipsoid by a latitude factor of about -0.45% (equator) to +0.9% (pole), computed from the ellipsoid formulas.
- **Precision.** 6 decimals (about 0.1 m). Tiles rebuilt from rounded values differ from the computed ones by less than 1e-6 degrees.

## The other fields

| field | with a sphere lattice |
|---|---|
| `crs` | Optional. Absent means longitude and latitude on WGS 84; carto-flow writes `EPSG:4326`. A projected `crs` is ignored with a warning, like one that cannot be parsed. |
| `references` | Longitude and latitude, as GeoJSON: rings closed, edges straight in longitude and latitude (not great circles), cut at longitude 180 and closed along a pole (RFC 7946). This also holds for `href` files. The two ring rules in one document must be stated in the specification. |
| `regions`, `groups`, `relations`, `properties`, `ext`, `title`, `producer` | Unchanged. |
| `assignment` | `[index, region id]`. |
| `format`, `version` | See choice 1. |

Text in the schema and specification that assumes a plane and has to change:

- "Coordinates are planar numbers in the units of `crs`, x east and y north" and the description of `crs`.
- The definition of a ring and of a polygon without area.
- "A hole is a group of unassigned tiles with no way out through other unassigned tiles." A closed sphere has no outside. For `sphere`: every connected group of unassigned tiles except the largest, which is what carto-flow already counts.
- "A background layer in the coordinates of the lattice" (holds, as longitude and latitude).

## Validity

A reader rejects, in addition to the existing rules:

- a coordinate out of range, or fewer than 3 corners;
- a corner 90 degrees or more from the center;
- a ring that, in the gnomonic projection centered on the center (where great circles are straight lines), crosses itself, has no area, or does not contain the center;
- `edges` or `corner_edges` pairs that name a missing tile or one tile twice.

The gnomonic check needs a few lines of vector arithmetic and passes on all 6012 tiles of the largest grid. As for planar lattices, a reader does not check that tiles do not overlap or that neighbor pairs match the geometry.

## A reader without projection code

A 1.0 reader written without `sphere` rejects the file ("lattice type"). A reader that supports `sphere` but cannot project can still use the data, assignment and neighbor pairs. To draw a flat longitude and latitude picture it has to: shift each corner to within 180 degrees of the tile's center longitude; close a ring that winds once around a pole along the pole line; cut at longitude 180. Drawing the raw corners as planar polygons gives bands across the whole map for the tiles on longitude 180 and slivers for the polar tiles. Straight segments instead of great circle arcs differ little at small tile sizes. The specification should give this recipe. There is no flat fallback in the file (decided).

## carto-flow: writing

`to_tilegram` on a computed sphere cartogram raises today. To write:

- The result has no `tiling_result` or tile set. Corners and neighbors come from the grid. The number of tiles fixes the grid indices (the layout always picks the same grid for a count), but `rotation` is not stored anywhere in the result or saved file. Store the grid indices and rotation on the result and in `save()`; results saved without them raise "compute the layout again". Recomputing relaxed grids may differ in the last digits between library versions; the comparison has a tolerance.
- `lattice`: the complete grid, so that any tile can be used in an editor.
- `regions`, `groups`, `relations`: as in the plane.
- `references`: the input outlines in longitude and latitude, cut at 180, simplified to 3% of a tile width in degrees (today's code derives the tolerance from `tile_size` in map units, which is meters here). For the world sample data this is about 0.17 MB.

## carto-flow: reading

`from_tilegram` builds a result with `projection="sphere"` and no `tiling_result`, as a computed one. The tile shapes, `tiles_gdf` and symbol placement can use the functions of the computed layout (`_local_tile`, `_tile_lonlat`, `to_result_coordinates`). Changes needed:

- validation (`_tilegram_read.py`): the new type and the rules above;
- `_used_part`: rings are today normalized with a planar orientation, which would reverse rings that cross longitude 180; reference rings may stay as they are;
- lattice building, rim and metrics: no planar union, `tile_step` or polygon tests; use the sphere versions of the land pieces and land cover;
- `apply_tilegram` on a computed sphere cartogram: requires the same tiles in the same order (centers and corners compared by angle, 1e-3 of the grid step, any start corner and direction); only the assignment is taken; then metrics are recomputed. No lattice extension is needed;
- `apply_tilegram` on a loaded document: today reads `tiling.tile_size`, which does not exist on the sphere.

An edited document can be checked for everything under Validity, plus, in `apply_tilegram`, unchanged lattice, regions, groups and tile counts. What does not round-trip is as for planar documents: `from_tilegram` followed by `to_tilegram` drops `ext`, `title`, unknown fields, unused reference fields and `href`. An edited lattice (tiles removed or reshaped) loads with `from_tilegram` and is refused by `apply_tilegram`.

## What else assumes a plane

| item | state |
|---|---|
| `plot_tiling` | raises on the sphere (checked); separate work, see choice 5 |
| `to_tilegram`, `apply_tilegram` | raise on the sphere (`to_tilegram` checked) |
| `to_geojson` | works on a computed sphere result (checked): longitude and latitude, cut at 180 |
| `save()` / `load()` | works on computed sphere results (checked); add the grid data above. Cartograms from documents save the document. |
| styling, `plot` | computed results already draw on the sphere. From a document the same per-tile symbols would be used (unverified). |
| `plot_displacement` and labels for a document without reference outlines | regions have no position; behavior on the sphere is unverified |
| `tilegram_schema` docstring, explanation pages | state a plane; update with the specification |

## Size

Largest grid (6012 tiles; the layout asks for at most 6000), JSON without indentation:

| part | size |
|---|---|
| lattice, 6 decimals | 1.6 MB (0.33 MB gzip) |
| lattice, full precision | 2.4 MB |
| of which `edges` | 0.25 MB |
| assignment of every tile, long region id | 0.22 MB |

A complete document stays near 2 MB. A periodic lattice is a few kilobytes, so sphere documents are much larger than planar ones. Building the outlines of all 6012 tiles takes about 6 s.

## Switching "auto"

`sphere_on_auto` of the tile layout becomes `True`. Tried by setting the flag:

- world data: computed on the sphere instead of Equal Earth, with the existing warning;
- world data with `tiling="square"`: raises (the sphere supports only hexagons);
- a few small countries spread over the globe: raises because the grid would need 46171 tiles (choice 4).

Migration note (section "Coordinates of the computation"):

> `TileLayout` with `projection="auto"` computes data that covers too much of the earth for one local projection on the sphere, with hexagon tiles of a grid of the whole earth, instead of in the Equal Earth projection. Tile outlines are in longitude and latitude. A tiling other than hexagon, or `offset`, raises for such data: pass `projection="EPSG:8857"` for the flat layout.

## Not verified

- No prototype of the reading code: that the computed-layout functions suffice to rebuild a result is from reading the code, apart from the tile outlines, which were rebuilt from rounded corners.
- The extended schema was run only on the example above.
- Reading time and memory of a 6012-tile document, and styling of a loaded sphere document.
