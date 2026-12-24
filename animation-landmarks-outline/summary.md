---
title: Animations draw landmarks, displacement coordinates and the style outline
description: Landmarks (and on request displacement coordinates) move with the map in the animations; region outlines follow the style as in the static plots
kind: pr
pr: 448
url: https://github.com/bright-fakl/carto-flow/pull/448
issue: 431, 434, 449
topic: flow, voronoi
project: carto-flow
branch: fix/animation-landmarks-outline
base: main
date: 2026-12-24 15:55
before: main @ f8bf078
after: fix/animation-landmarks-outline @ 3b173ed
inputs: contiguous US states by population (EPSG:5070), world countries by population on the sphere, bundled sample cities
---

## Short answer

- `animate_morph_history`, `animate_geometry_keyframes`, `animate_workflow` and `animate_voronoi_history` draw the
  landmarks of a result, moving with the map. The flow animations draw displacement coordinates with `show_coords=True`.
- The flow animations draw region outlines from the style's `edge` and `linewidth` channels, as `plot()` does.
  Before, they drew none, also with the default style.
- `animate_voronoi_history` shows the whole map (issue 449); its axis limits came from the generator points.
- Placing landmarks into cells is faster: about 1 s instead of 5 s for 9 cities and a disc on the US states. Static
  Voronoi, symbol and grouped cartograms use the same placement and gain the same.
- Cartogram geometry is unchanged. Placed landmarks change slightly where a cell is much larger than its region.

```python
anim = animate_morph_history(cartogram, interpolation="linear", show_coords=True,
                             landmark_style={"color": "black"})
```

## Choices to confirm

| Choice | As built | Where to change |
|---|---|---|
| Landmarks | drawn by default (`show_landmarks=True`) | parameter default |
| Displacement coordinates | only with `show_coords=True` | parameter default |
| Between snapshots and between cartograms | interpolated if the set has the same name, number of geometries and vertices; else the nearest | `Overlay._blend` |
| Voronoi outline | series color, width 0.4; a style's `edge`/`linewidth` replaces them only if it differs from the values of the built-in `default` and `dark` styles, so setting exactly such a value has no effect | `_own_channel` |
| Colors | landmarks `highlight_color`, coordinates `series_color` | `landmark_style_of`, `coords_style_of` |

## Plane

![Animation](flow.gif)

![Last frame](flow.png)

## Outline

![Outline](outline.png)

The fill of the animation (one color without `facecolor=`) differs from that of `plot()` (percentage errors), as before.

## Sphere

![Sphere](sphere.png)

## Voronoi

![Voronoi](voronoi.png)

The distorted disc is where the landmark polygon ends inside a narrow cell; the drawn positions equal
`result.landmarks` in the last frame.

## Speed of the landmark placement

Measured on US states, population-weighted Voronoi cells, 2 threads, on a shared machine (repeated runs vary by up to a
factor of two).

| | before | after |
|---|---|---|
| one placement, 9 cities and a disc | 4.7 to 5.6 s | 0.5 to 1.1 s |
| one placement, 1182 points in all states | 5.9 s | 3.5 s |
| building the animation, 15 iterations, 9 cities and a disc | about 110 s | 15 to 17 s |
| the same with `show_landmarks=False` | | 0.1 s |

Changes made:

- The cause of most of the time: a small region with a large cell meshed the cell with the region's triangle size, up to
  124,000 points. Such a mesh now has a few thousand points. This changes positions.
- Without a change of positions: distance tests only for points inside the polygon and with an indexed outline, sorting
  instead of hashing to find mesh edges, and vertex positions along an outline by summing its edges.

Not done: interpolating between a few placements. It was measured on 60 iterations and rejected: with every second
iteration placed, positions are off by up to 140 km on a map of 2800 km, because cells and placements jump between
iterations.

### Change of positions

Against the previous placement, 1182 points in two iterations: 47 moved by more than 1 m in each, at most 3.8 km. 9
cities and a disc: at most 3 points, at most 2.1 km. Figure with 522 points and final cells of 15 iterations: 25 moved
by more than 1 m, at most 1.2 km.

![Placement](placement.png)

## Verified

- `tests/test_animation_overlays.py`; the animation, plot, style, Voronoi, sphere, landmark, compaction, symbol and
  grouped test files; `mypy` and pre-commit.
- Manual runs: flow history with both interpolations, with and without precomputation and fill values; `[input,
  cartogram]` keyframes; `morph_timeline`; a two-run workflow; `morph_geometries`; the sphere in Equal Earth,
  longitude and latitude, and orthographic.

## Not covered

- Voronoi landmarks are still placed into the cells of every recorded iteration when the animation is built, so long
  histories take long (about 1 s per iteration for a few cities). `show_landmarks=False` skips it. They need
  `record_cells=True`; the sphere method records no history, so the limits on the sphere are not covered by a history
  there; the orthographic and longitude/latitude views of a planar result are tested.
- `animate_fields` and `animate_workflow_fields` draw no landmarks. `uniform=True` positions are not offered.
- A turning globe is not available yet (issue 401).
