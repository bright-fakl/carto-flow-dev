---
title: "Packing on the sphere"
description: Whether the packing layout can take a sphere mode instead of the separate sphere layout of PR 255. A prototype does better than that layout on neighbors and directions, with flat results unchanged. Recommendation - sphere mode for packing and centroid, no separate layout.
kind: exploration
date: 2026-12-11 01:42
issue: 89
url: https://github.com/bright-fakl/carto-flow/issues/89
topic: symbol
project: carto-flow
related: sphere-symbols-pr, sphere-3-0-decisions
before: feat/sphere-symbols @ 6999033 (PR 255), layout="sphere"
after: prototype only (scripts/); nothing in the library changed or pushed
inputs: Natural Earth world countries (177 regions, population); Africa (51) and South America (13) for the comparison with flat packing; 200, 500 and 1000 random symbols for run time.
status: led-to
closed: 2026-12-11 01:51
---

## Question

PR 255 adds `SphereLayout`, a second, simpler placement algorithm. Can `PackingLayout` do the same work, so that the sphere is a mode of an existing layout?

## How the prototype works

The packing simulator works on offsets between pairs of symbols: differences, lengths, directions and moves. In the prototype:

- a symbol is a 3-D unit vector, and its radius is an angle;
- the distance of two symbols is the arc, computed from the straight-line distance;
- forces are made tangent to the sphere, and symbols are put back on the sphere after each move;
- the original direction between two neighbors, used by the topology force, is carried along as the pair moves;
- the global expansion step is skipped, because a sphere cannot be scaled up about a point.

The change to the simulator is 59 added and 12 removed lines (`scripts/sphere_patch.py`). Flat results are bit-identical for circles and squares (4 of 4 cases). Input preparation and drawing are taken from PR 255 unchanged.

## World countries by population

![World countries: PR 255 and three packing settings](sphere_packing.png)

| | PR 255 | packing, default | packing, `geographic` | packing, `compactness=0` |
|---|---|---|---|---|
| overlapping pairs | 0 | 0 | 0 | 0 |
| neighbor pairs that touch | 45 % | 57 % | 53 % | 56 % |
| change of neighbor direction, median | 25° | 13° | 15° | 12° |
| change of neighbor direction, 90th percentile | 76° | 38° | 53° | 36° |
| distance from the region, median | 6.5° | 4.8° | 2.6° | 5.5° |
| distance from the region, largest | 33° | 49° | 39° | 34° |
| run time | 2.8 s | 2.9 s | 1.7 s | 2.8 s |

With the default settings, `compactness` pulls every symbol toward the center of the data. Data that cover the globe have no meaningful center, and South America ends far from its place. `compactness=0` avoids this.

## One continent: sphere and flat packing

Flat packing used a Lambert azimuthal equal-area projection centered on the continent. Symbol sizes are equal (ratio 1.000). Positions differ by the following number of median symbol radii:

| | median | largest |
|---|---|---|
| Africa, default | 0.7 | 8.1 |
| Africa, `compactness=0` | 0.5 | 3.3 |
| South America, default | 0.3 | 2.1 |
| South America, `compactness=0` | 0.4 | 0.7 |

## Run time

100 iterations, random symbols covering a quarter of the sphere.

| symbols | flat | sphere |
|---|---|---|
| 200 | 0.8 s | 1.4 s |
| 500 | 6.1 s | 8.9 s |
| 1000 | 25 s | 37 s |

The sphere runs report more pairs closer than the requested gap than the flat runs. The shortfall is below 0.01 % of a radius, and no two symbols touch.

## Other layouts

| layout | sphere mode |
|---|---|
| packing | yes, as above |
| centroid | feasible: its overlap removal is the same kind of pairwise code (not prototyped) |
| flow density | no: it computes on a flat grid |
| tiles | no: a sphere has no regular tiling |

## Recommendation

- Do not merge `SphereLayout`. Give `PackingLayout` and the centroid layout a sphere mode, selected by `projection="sphere"`. Packing is the default layout of `create_symbol_cartogram`.
- Reuse from PR 255: region centers, neighbors across longitude 180, symbol drawing and conversion to longitude and latitude.
- On the sphere, ignore `compactness` and `expansion`, and raise for `shape="square"`: axis-aligned squares have no consistent axes on a sphere.
- `group_by` should work, because its force is the same pairwise code. The prototype carries it, but it was not run on the sphere.

## Open

- With `projection="auto"`, data covering more than 80° select the sphere. For flow density and tiles the choice is to raise, or to fall back to an equal-area projection of the whole earth.
- Not tested: squares are excluded; `group_by`, `tile_count`, regions on the poles, the iteration history and `save()`/`load()` on the sphere.
- Estimate: about 250 to 350 lines with tests, most of the input and drawing code taken from PR 255.
