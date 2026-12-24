---
title: Animations draw landmarks, displacement coordinates and the style outline
description: Landmarks (and on request displacement coordinates) move with the map in the animations; region outlines follow the style as in the static plots
kind: pr
pr: 448
url: https://github.com/bright-fakl/carto-flow/pull/448
issue: 431, 434
topic: flow, voronoi
project: carto-flow
branch: fix/animation-landmarks-outline
base: main
date: 2026-12-24 15:55
before: main @ f8bf078
after: fix/animation-landmarks-outline @ 2b6d668
inputs: contiguous US states by population (EPSG:5070), world countries by population on the sphere, bundled sample cities
---

## Short answer

- `animate_morph_history`, `animate_geometry_keyframes`, `animate_workflow` and `animate_voronoi_history` draw the
  landmarks of a result, moving with the map. The flow animations draw displacement coordinates with `show_coords=True`.
- The flow animations draw region outlines from the style's `edge` and `linewidth` channels, as `plot()` does.
  Before, they drew none, also with the default style.
- Cartogram results are unchanged; only what the animations draw changes.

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
`result.landmarks` in the last frame. The cut-off top edge is the same before and after: the axis limits of this
animation come from the generator points, not from the cells.

## Verified

- New `tests/test_animation_overlays.py` (21 tests); the animation, plot, style, Voronoi and sphere test files; `mypy`
  and pre-commit.
- Manual runs: flow history with both interpolations, with and without precomputation and fill values; `[input,
  cartogram]` keyframes; `morph_timeline`; a two-run workflow; `morph_geometries`; the sphere in Equal Earth,
  longitude and latitude, and orthographic.

## Not covered

- Voronoi landmarks are placed into the cells of every recorded iteration when the animation is built: about 6.5 s per
  iteration for 9 points in 9 states (16 iterations: about 110 s). `show_landmarks=False` skips it. They need
  `record_cells=True`; the sphere method records no history.
- `animate_fields` and `animate_workflow_fields` draw no landmarks. `uniform=True` positions are not offered.
- A turning globe is not available yet (issue 401).
