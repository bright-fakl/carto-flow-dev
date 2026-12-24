---
title: Animate cartograms on a turning globe
description: animate_globe draws flow and Voronoi histories and keyframes on a globe, seen from a fixed or a turning point of view
kind: pr
pr: 451
url: https://github.com/bright-fakl/carto-flow/pull/451
issue: 401
topic: flow, voronoi
project: carto-flow
branch: feat/globe-animation
base: main
date: 2026-12-24 19:05
before: main @ 1df1d8f
after: feat/globe-animation @ 4e719fe
inputs: world countries by population (flow, computed on the sphere), contiguous US states (Voronoi, computed in a projected system)
---

## Short answer

- `animate_globe(data, view=...)` animates a flow cartogram with snapshots, a Voronoi cartogram with a recorded history,
  or a list of keyframes on a globe. `view` is one place, or a start and an end to turn between.
- Each frame is interpolated in the computed coordinates, converted to the view of that frame and cut at the horizon.
- Landmarks and displacement coordinates are carried along. Border color and width come from the style.
- Map animations and cartogram results are unchanged.

```python
from carto_flow import animate_globe
from carto_flow.flow_cartogram.animation import save_animation

fixed = animate_globe(cartogram, view=(70, 20), interpolation="linear", facecolor="pop_est", norm="log")
turning = animate_globe(cartogram, view=(world[world.name == "Brazil"], (110, 30)), interpolation="linear")
save_animation(turning, "turning.gif", fps=8)
```

## Fixed view

![Fixed view](fixed.gif)

## Turning view

![Turning view](turning.gif)

## Frames

Top: fixed view. Bottom: turning view. Left to right: frames 1, 9, 17 and 24. The first column is the input outline.

![Frames](frames.png)

## Voronoi history, turning

US states, 20 recorded iterations, one frame each.

![Voronoi history](voronoi.gif)

## Times

World cartogram with two landmark sets, 24 frames, 5 x 5 in at 90 dpi, 2 threads ([script](measure.py)):

| animation | build | save GIF |
|---|---|---|
| map (`animate_morph_history`, 8 x 4.5 in) | 6.9 s | 1.9 s |
| globe, fixed view | 6.4 s | 4.9 s |
| globe, turning view | 3.5 s | 4.2 s |

The builds ran in one process in this order, so the first includes one-time warm-up. The Voronoi animation took about
11 s to make and save (20 frames): converting projected cells to longitude and latitude is the main cost.

The gallery example builds in about 15 s, and each of its two embedded players takes about 5 s more and 3 MB of page.

## Design choices to confirm

1. A new function `animate_globe` with `view=`, following the rule that globe functions take `view=` and map plot
   functions take `projection=`. The alternative is `view=` on each of the three animation functions.
2. `view` is one place or a `(start, end)` pair. A turn goes the shorter way around the earth at constant speed over all
   frames; longitude and latitude change evenly (no great-circle path, no easing, no separate turn duration or holds).
3. Without `view`, the view is fixed on the middle of the first frame.
4. Ocean and graticule as in `plot_globe`; flow and Voronoi regions have one fill color by default, and Voronoi cells
   are drawn opaque with the same borders as flow regions, unlike the light cells of the map animation.
5. Keyframe lists are accepted besides the two histories of the issue.
6. A Voronoi animation keeps one frame per iteration, so the length of its turn is set by the history.

## Not covered

- A full documentation build was not run; the gallery script was run directly.
- Video (mp4) output was not tried.
- Voronoi cartograms computed on the sphere record no history, so only projected ones can be animated.
- Symbol, proportional and dot animations have no globe form.
