---
title: Animations cut shapes like the plots; the antipode in laea and aeqd views
description: The flow and keyframe animations interpolate in the computed coordinates and convert each frame as it is drawn. A region around the point opposite the center of a laea or aeqd view no longer fills the disk.
kind: pr
pr: 404
url: https://github.com/bright-fakl/carto-flow/pull/404
topic: plotting
project: carto-flow
branch: fix/view-animation-cut
base: main
date: 2026-12-23
before: before_rotated.png
after: after_rotated.png
inputs: bundled world data (population), flow cartogram on the sphere (grid 128, snapshot every 10); Voronoi cartogram of the same data in EPSG:8857
---

Follow-up of PRs 399 and 400.

## Order of the steps

Before: the keyframes were converted to the view and then interpolated vertex by vertex, so nothing could be cut.
Now: the keyframes are interpolated in the coordinates of the computation, and each frame is projected, cut at the edge of the map or at the horizon, and drawn. The coordinate system of the axes is a value of each frame in the code (issue 401 will vary it).

Each pair shows the input outlines and an animation frame (between two snapshots, iteration 237).

### Rotated view, `+proj=eqearth +lon_0=150`

Before

![before, rotated](before_rotated_pair.png)

After

![after, rotated](after_rotated_pair.png)

![before, rotated, animation](before_rotated.gif) ![after, rotated, animation](after_rotated.gif)

### Default view (Equal Earth)

Before, one region that had wound past longitude 180 (Antarctica, down to 444 degrees west) set the limits of the axes, and the map filled a third of the width. It is now cut and drawn inside the map.

Before

![before, default](before_default_pair.png)

After

![after, default](after_default_pair.png)

![before, default, animation](before_default.gif) ![after, default, animation](after_default.gif)

### Orthographic view

Before, hidden vertices were moved onto the horizon. Now each frame is cut there, as `plot` does.

Before

![before, orthographic](before_ortho_pair.png)

After

![after, orthographic](after_ortho_pair.png)

![before, orthographic, animation](before_ortho.gif) ![after, orthographic, animation](after_ortho.gif)

## The point opposite the center, laea and aeqd

A polygon that contains this point is now the part of the disk outside its boundary. In the two views centered on 10 N, 120 E the point is in Brazil, in the view centered on 80 N it is in Antarctica.

Before

![antipode, before](before_antipode.png)

After

![antipode, after](after_antipode.png)

In aeqd, Russia and Antarctica are reported as invalid by shapely in some views, on main as well as on the branch.

## Difference of the default frames

Compared with main, 30 frames (10 for Voronoi), `projection="auto"` and `None`.

| Case | Difference |
|---|---|
| Planar result (US states), Voronoi history | identical |
| Keyframes from the plane with `projection=None` | identical |
| Sphere result, at a keyframe | same place on the earth; regions past longitude 180 are cut and drawn on the other side |
| Sphere result, between snapshots (midpoints, 175 regions with a constant vertex count) | median 0.25 km, 99th percentile 2.4 km, maximum 11.6 km |

The difference between snapshots comes from interpolating in the plane instead of in Equal Earth.

Area in which a converted frame differs from the static conversion used by `plot`, as a share of the drawn area (last snapshot): at most 0.1 % over Equal Earth, longitude and latitude, rotated Equal Earth, two orthographic, two laea, one aeqd and one conic view.

## Time

Time to create and save a world animation (177 regions, 30 frames, GIF), seconds, two threads, one run.

| Case | view | main | branch |
|---|---|---|---|
| morph history, linear | Equal Earth | 7.6 | 10.4 |
| morph history, linear | None | 7.8 | 9.6 |
| geometry keyframes | Equal Earth | 6.2 | 7.4 |
| geometry keyframes | None | 6.1 | 6.1 |
| workflow | Equal Earth | 2.7 | 3.4 |
| workflow | None | 2.7 | 3.5 |
| US states history | planar | 4.8 | 4.5 |
| Voronoi history, 10 frames | planar | 1.4 | 1.4 |

Conversion of one world frame on the branch:

| View | ms per frame |
|---|---|
| Equal Earth | 18 |
| longitude and latitude | 16 |
| rotated Equal Earth | 39 |
| laea | 63 |
| orthographic | 73 |

## Not changed

- Interrupted, transverse and oblique projections; Voronoi label positions.
- Lines that pass through the point opposite the center of a laea or aeqd view.
- `animate_workflow` with `interpolation="linear"` on the world data raises `ValueError`, on main as well: regions differ in their vertex counts between the original and the morphed state.
