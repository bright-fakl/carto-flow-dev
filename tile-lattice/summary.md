---
title: Tile solver on a lattice description
description: The tile solver reads tile centers, normals, neighbors and distances from a Lattice, so that a lattice on another surface can be added without a curved branch. Planar results are bit-identical to main.
kind: pr
pr: 369
url: https://github.com/bright-fakl/carto-flow/pull/369
topic: tile layouts on the sphere
project: carto-flow
branch: refactor/tile-lattice
base: main
date: 2026-12-21
before: origin/main
after: refactor/tile-lattice
inputs: US states, Europe and world countries (bundled data); synthetic points with a boundary
---

# Tile solver on a lattice description

Nothing changes for users, so there are no result figures. The page shows the interface, the evidence that planar results are identical, and the run time.

## Interface

`Lattice` (`layouts/tiles/_lattice.py`) is what the solver sees of the tiles:

```python
@dataclass(frozen=True)
class Lattice:
    centers: NDArray[np.float64]   # (m, 3) tile centers
    normals: NDArray[np.float64]   # (m, 3) unit normal of the surface at each tile
    nbrs: list[list[int]]          # neighbors of each tile
    ahead: NDArray[np.int64]       # (m, a) tile one step along each shared direction, or -1

    @classmethod
    def planar(cls, centers, nbrs) -> "Lattice": ...   # z = 0, normal (0, 0, 1)
    def squared_distance(self, points) -> NDArray: ...  # (k, 3) points -> (k, m)
```

The plane is the case `z = 0`, normal `(0, 0, 1)`. A lattice on another surface supplies its own centers, normals, `ahead` (one column of -1 if no direction is shared by all tiles) and distance. The only place where the surface matters in the kernel is the direction of a touching pair:

```python
# direction between the two tiles (d) and between the two regions (p), 3D
n = normals[ta] + normals[tb]
along = (p . n) / (n . n)
p -= along * n                       # keep the part perpendicular to the normal
cos = (d . p) / (|d| |p|)
```

For the plane `n = (0, 0, 2)` and `p_z = 0`, so `along = 0` and `p` is unchanged. The callers:

```python
lattice = Lattice.planar(centers, nbrs)                      # tiles layout, once
tile_of = assign_single(geometries, working, part, lattice, polygons, step, links, usable)
tile_of = arrange_members(tile_of, group, links, lift(position), lattice, step)
```

`assign_single` builds the costs with `lattice.squared_distance`, and `arrange_members` uses it for its displacement cost. Region positions are 3D points (`lift(xy)` pads `z = 0`). The land under each tile, coasts and the allocation still read planar geometry; they are the parts a spherical lattice replaces.

## Bit-identity

`cases.py` (scratch directory) runs 33 layouts on main (a copy of `origin/main` source) and on the branch and hashes the positions and scales of all transforms, the tile centers, and the WKB of all symbols (SHA-256, first 12 hex digits shown). `NUMBA_NUM_THREADS=1` for the table (the annealing runs in Python threads, and the numba kernels are not parallel, so the result is also identical with 2 threads, checked). Main was run twice with itself as a check of determinism: identical.

| case | regions | main | branch | identical |
|---|---|---|---|---|
| us-hexagon | 51 | `a13f8317f037` | `a13f8317f037` | yes |
| europe-hexagon | 39 | `71e1518f9135` | `71e1518f9135` | yes |
| us-square | 51 | `ccf08116a862` | `ccf08116a862` | yes |
| europe-square | 39 | `a15ce9fd024b` | `a15ce9fd024b` | yes |
| us-triangle | 51 | `842ea8bc450c` | `842ea8bc450c` | yes |
| europe-triangle | 39 | `fa9d1d5bc69a` | `fa9d1d5bc69a` | yes |
| us-rot17-off | 51 | `6c709651d0d0` | `6c709651d0d0` | yes |
| us-square-rot40-off | 51 | `0ed24c49fd05` | `0ed24c49fd05` | yes |
| us-tilescale | 51 | `1db983c33f5c` | `1db983c33f5c` | yes |
| us-separate-c0.0 | 51 | `a13f8317f037` | `a13f8317f037` | yes |
| world-separate-c0.0 | 176 | `95bce0a17734` | `95bce0a17734` | yes |
| us-separate-c0.6 | 51 | `a13f8317f037` | `a13f8317f037` | yes |
| world-separate-c0.6 | 176 | `1399b523781b` | `1399b523781b` | yes |
| us-connected-c0.0 | 51 | `b81064c8ca53` | `b81064c8ca53` | yes |
| world-connected-c0.0 | 176 | `faff319a381b` | `faff319a381b` | yes |
| us-connected-c0.6 | 51 | `03f1453a6130` | `03f1453a6130` | yes |
| world-connected-c0.6 | 176 | `f792c3d15184` | `f792c3d15184` | yes |
| us-spaced-c0.0 | 51 | `b79c735abda8` | `b79c735abda8` | yes |
| world-spaced-c0.0 | 176 | `d7a72db279ab` | `d7a72db279ab` | yes |
| us-spaced-c0.6 | 51 | `8241cd93f6aa` | `8241cd93f6aa` | yes |
| world-spaced-c0.6 | 176 | `99505843efd4` | `99505843efd4` | yes |
| world-plane | 176 | `95bce0a17734` | `95bce0a17734` | yes |
| world-auto | 176 | `95bce0a17734` | `95bce0a17734` | yes |
| world-hex-rot | 176 | `4062abfec8e1` | `4062abfec8e1` | yes |
| us-tile_count | 102 | `dafa000b09b7` | `dafa000b09b7` | yes |
| europe-tile_count | 78 | `c250e4a08005` | `c250e4a08005` | yes |
| us-group_by | 51 | `8bbe383e0299` | `8bbe383e0299` | yes |
| us-group_by-adj | 51 | `dfdaddcef2b7` | `dfdaddcef2b7` | yes |
| us-adjacency | 51 | `3aee3d2e1bcb` | `3aee3d2e1bcb` | yes |
| us-compact1 | 51 | `01418dff8f42` | `01418dff8f42` | yes |
| points-hex | 14 | `925abc527357` | `925abc527357` | yes |
| points-square | 14 | `93d747eae06b` | `93d747eae06b` | yes |
| points-spaced | 14 | `925abc527357` | `925abc527357` | yes |

All 33 hashes are equal, also with `NUMBA_NUM_THREADS=2` (main against branch). Cases: tilings hexagon, square, triangle on US states and Europe; `rotation`/`offset` on US and world; `tile_scale`; `components` separate/connected/spaced with `compactness` 0 and 0.6 on US and world; `tile_count`; `group_by` without and with a supplied `adjacency` (this reaches `arrange_members`); supplied `adjacency`; point input with a boundary in hexagon, square (rotated) and spaced.

## Run time

Best of 5 warm runs of the whole `create_symbol_cartogram` call, alternating main and branch, `NUMBA_NUM_THREADS=2`, two rounds:

| input | main (s) | branch (s) |
|---|---|---|
| US states | 0.205 / 0.252 | 0.229 / 0.254 |
| world, hexagon | 2.587 / 3.094 | 2.567 / 2.819 |
| world, square | 2.543 / 2.745 | 2.214 / 2.476 |

The whole 33-case run takes 46.4 s on main and 46.6 s on the branch (1 thread). No slowdown beyond the noise between rounds.

## Tests

New `tests/test_symbol_cartogram_tiles_lattice.py` (planar lattice, directions, squared distance, `lift`, the cost of a touching pair on a planar lattice, and its invariance under a 3D rotation of centers, normals and positions). 538 tests of the tile, symbol, point input, tilegram and sphere layouts pass; mypy and pre-commit pass.

## Not covered

No sphere, grid or option is added. The tile polygons, `covered_share`, coasts and the allocation are still planar.
