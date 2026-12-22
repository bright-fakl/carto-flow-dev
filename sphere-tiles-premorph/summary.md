---
title: pre_morph for the tile layout on the sphere
description: TileLayout(pre_morph=True) with projection="sphere" deforms the regions by the flow cartogram on the sphere and assigns tiles by the deformed shapes.
kind: pr
pr: 386
url: https://github.com/bright-fakl/carto-flow/pull/386
topic: sphere tiles
project: carto-flow
branch: feat/sphere-tiles-premorph
base: main
date: 2026-12-21
before: fig_<input>.png, left panel (no pre_morph)
after: fig_<input>.png, middle panel (pre_morph)
inputs: world countries without Antarctica, Europe without Russia, US states, East Asia and Oceania across longitude 180
---

# pre_morph for the tile layout on the sphere

On the plane `pre_morph` runs a flow cartogram on the pieces (weight = tile count); the morphed shapes become `working`,
and the solver takes its targets, the outline allocation and the transport cost from them. On the sphere it raised.

## Design

`morph_pieces` (in `_on_sphere.py`) converts the pieces to longitude/latitude, runs
`create_flow_cartogram(..., projection="sphere")` with the tile counts as values, and takes the snapshot geometries,
which are already in the layout's cylindrical plane. Failure or an empty shape warns and falls back to the input, as on
the plane. `_SphereProblem` takes `working`; its `_positions` returns the stored vectors for the input regions and the
centers of the shapes for any other list. The outlines for the allocation and the transport cost use `working`; land
masses, land share and the usable tiles use the input. `TileMetrics.pre_morphed` is set.

```python
from carto_flow.symbol_cartogram import TileLayout
create_symbol_cartogram(world, "pop_est", layout=TileLayout(pre_morph=True), projection="sphere",
                        tile_count="tiles")
```

## Figures (left: no pre_morph, middle: pre_morph, right: morphed shapes in red; grey: input outline)

![world](fig_world.png)
![europe](fig_europe.png)
![us](fig_us.png)
![pacific](fig_pacific.png)

## Run time (2 numba threads; seconds; morph alone in parentheses)

| input | regions | no pre_morph | pre_morph |
|---|---|---|---|
| world | 176 | 8.7 | 8.3 (1.0) |
| europe | 38 | 7.0 | 2.0 (0.1) |
| us (tile_scale 3) | 51 | 6.5 | 2.9 (0.2) |
| pacific | 13 | 2.4 | 1.0 (0.1) |

The first call of each process includes numba compilation, so the no-pre_morph column is inflated. The morph adds
about 1 s for the whole earth.

Metrics (regions correct / holes / split groups): all regions get their tiles in every run; world holes 3 -> 0.

## Identity

24 runs (planar and sphere, with and without tile_count, rotation, compactness, planar `pre_morph=True` and `False`),
hash of the tile outlines and assignments, `main` against this branch, 1 numba thread: all 24 hashes equal
(`ident_main.txt`, `ident_branch.txt`).

## Parity with the plane, warning, point input

Both domains call `morph_pieces` (`tiles/_premorph.py`): same options, weights, `make_valid`, fallback, warnings, metric.
The sphere differs in the input conversion (`from_plane`, crs 4326, `projection="sphere"`) only. Neither domain warns
when the morph stops at `n_iter` without converging (status `completed`). `pre_morph` raises `ValueError` for point
input on both domains. Identity: 24 runs equal to main after the refactor.

## Warning when the morph stops early

`morph_pieces` warns on both domains when the flow status is not converged (stalled or completed), with the error of
the best iterate and the remedy `MorphOptions(n_iter=...)`. Default runs (`n_iter=100`) on world, Europe, US and the
Pacific set do not warn, on the plane (`projection="auto"`) or the sphere. Results unchanged (24 identity runs equal).
