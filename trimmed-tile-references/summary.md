---
title: "Tilegrams of a lattice trimmed to the map"
description: The tile set keeps in step with the tiles that are removed beyond the outline of the map
kind: pr
pr: 490
url: https://github.com/bright-fakl/carto-flow/pull/490
topic: symbol
project: carto-flow
branch: fix/trimmed-tile-references
base: main
date: 2026-12-26
before: a reloaded tilegram of a world map places the tiles elsewhere; the plot in longitude and latitude raises
after: every tile is reloaded where it was; computed layouts are unchanged
inputs: twelve boxes of 30 by 20 degrees around the equator, projection="EPSG:8857"
---

## Cause

On a map of the whole earth, the tiles beyond the outline of the map are removed from the lattice. The polygons,
transforms and adjacencies were filtered, the tile set was not. The tilegram export reads the cell of each tile from the
tile set, so it wrote the references of other tiles. In the example the tiling has 31 tiles and its tile set had 65.

## Fix

Each field of the tiling result declares how it follows a selection of tiles, one operation applies this to all fields,
and a per-tile field of the wrong length is refused. Applying a tilegram that uses a tile outside the lattice now trims
the added tiles in the same way, except those that the document assigns.

## Result

![Input, computed layout, and the layout reloaded from its tilegram before and after](roundtrip.png)

## Checked

| Input | Tiles / tile set before | Tiles / tile set after |
|---|---|---|
| World, Equal Earth, hexagons | 31 / 65 | 31 / 31 |
| World, Robinson, squares | 24 / 48 | 24 / 24 |
| World, Mollweide, triangles | 46 / 62 | 46 / 46 |
| North polar map | 31 / 39 | 31 / 31 |
| Planar, not trimmed | 39 / 39 | 39 / 39 |

The computed layouts are identical before and after, also without a coordinate system and on the sphere.

## Open

A document that itself assigns a tile beyond the outline is applied, but the tile grid cannot be plotted in longitude
and latitude then.
