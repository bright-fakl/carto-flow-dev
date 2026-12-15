---
title: "Sphere cartograms: plain defects (G16, part 1)"
description: Shared borders after conversion, a lost hole around a pole, compaction on a spherical earth model and projection names.
kind: pr
pr: 301
url: https://github.com/bright-fakl/carto-flow/pull/301
topic: sphere
project: carto-flow
branch: chore/sphere-helpers
base: main
date: 2026-12-15 15:00
before: main @ 54acc5c
after: chore/sphere-helpers @ 1b996d3
inputs: Africa from the world countries; a ring around the north pole
---

## Defects

| defect | before | after |
|---|---|---|
| Africa projected and converted back, invalid coverage rows (input: 4) | 12 | 4 |
| Ring around a pole, `to_lonlat(split=False)`, area on the earth (planar 1.178e13 m²) | 1.257e13 (hole lost) | 1.178e13 |
| `compact_coverage` with `+proj=longlat +R=6371000` | `CRSError` | runs |
| `equal_area_crs` names | `unknown` | named |
| `equal_area_crs("laea", data=world)` | a projection centered on an arbitrary point | `ValueError` that names `kind="cylindrical"` |

## A ring around a pole, converted without splitting

![pole](pole.png)

On `main` the hole around the pole is filled, up to latitude 90.

## Left open

Voronoi on the sphere treats geodetic latitude as latitude on the equal-area sphere; it goes with the other Voronoi
fixes (G17). Regions larger than a hemisphere and fewer public helpers follow as two more pull requests.
